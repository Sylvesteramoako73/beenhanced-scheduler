import logging
import os
import time

import requests

from config import TIKTOK_ACCESS_TOKEN

logger = logging.getLogger(__name__)

TIKTOK_API = "https://open.tiktokapis.com/v2"
CHUNK_SIZE = 10 * 1024 * 1024  # 10 MB


def post_video(video_path: str, caption: str) -> str | None:
    file_size = os.path.getsize(video_path)
    total_chunks = max(1, (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE)

    init = requests.post(
        f"{TIKTOK_API}/post/publish/video/init/",
        headers={
            "Authorization": f"Bearer {TIKTOK_ACCESS_TOKEN}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        json={
            "post_info": {
                "title": caption[:2200],
                "privacy_level": "PUBLIC_TO_EVERYONE",
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": file_size,
                "chunk_size": CHUNK_SIZE,
                "total_chunk_count": total_chunks,
            },
        },
    )

    if not init.ok:
        logger.error(f"TikTok init failed: {init.text}")
        return None

    data = init.json().get("data", {})
    publish_id = data.get("publish_id")
    upload_url = data.get("upload_url")

    if not _upload_chunks(video_path, upload_url, file_size):
        return None

    return _poll_publish_status(publish_id)


def _upload_chunks(video_path: str, upload_url: str, file_size: int) -> bool:
    offset = 0
    chunk_num = 0

    with open(video_path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break

            end = min(offset + len(chunk) - 1, file_size - 1)
            resp = requests.put(
                upload_url,
                headers={
                    "Content-Range": f"bytes {offset}-{end}/{file_size}",
                    "Content-Type": "video/mp4",
                },
                data=chunk,
            )

            if resp.status_code not in (200, 201, 206):
                logger.error(f"TikTok chunk {chunk_num} failed: {resp.text}")
                return False

            offset += len(chunk)
            chunk_num += 1

    logger.info(f"Uploaded {chunk_num} chunk(s) to TikTok")
    return True


def _poll_publish_status(publish_id: str, max_attempts: int = 20) -> str | None:
    for _ in range(max_attempts):
        time.sleep(15)
        resp = requests.post(
            f"{TIKTOK_API}/post/publish/status/fetch/",
            headers={
                "Authorization": f"Bearer {TIKTOK_ACCESS_TOKEN}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json={"publish_id": publish_id},
        )

        if not resp.ok:
            continue

        status_data = resp.json().get("data", {})
        status = status_data.get("status")

        if status == "PUBLISH_COMPLETE":
            post_ids = status_data.get("publicaly_available_post_id", [])
            post_id = post_ids[0] if post_ids else publish_id
            logger.info(f"TikTok post published: {post_id}")
            return post_id

        if status in ("FAILED", "ERROR"):
            logger.error(f"TikTok publish failed: {status_data}")
            return None

    logger.error("TikTok publish timed out")
    return None
