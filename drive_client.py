import io
import os
import logging

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from config import GOOGLE_DRIVE_FOLDER_ID, GOOGLE_CREDENTIALS_FILE, TEMP_DIR

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
TOKEN_FILE = "data/token.json"

SUPPORTED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
SUPPORTED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/x-msvideo"}


def get_drive_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(GOOGLE_CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("drive", "v3", credentials=creds)


def list_new_files() -> list[dict]:
    service = get_drive_service()
    results = service.files().list(
        q=f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and trashed=false",
        fields="files(id, name, mimeType, createdTime)",
        orderBy="createdTime desc",
        pageSize=50
    ).execute()

    all_files = results.get("files", [])
    supported = [
        f for f in all_files
        if f["mimeType"] in SUPPORTED_IMAGE_TYPES | SUPPORTED_VIDEO_TYPES
    ]
    logger.info(f"Found {len(supported)} supported files in Drive folder")
    return supported


def download_file(file_id: str, filename: str) -> str:
    service = get_drive_service()
    request = service.files().get_media(fileId=file_id)

    local_path = os.path.join(TEMP_DIR, filename)
    with io.FileIO(local_path, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

    logger.info(f"Downloaded {filename}")
    return local_path


def is_video_mime(mime_type: str) -> bool:
    return mime_type in SUPPORTED_VIDEO_TYPES


def guess_mime(filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1]
    mapping = {
        "jpg": "image/jpeg", "jpeg": "image/jpeg",
        "png": "image/png", "webp": "image/webp",
        "mp4": "video/mp4", "mov": "video/quicktime", "avi": "video/x-msvideo",
    }
    return mapping.get(ext, "image/jpeg")
