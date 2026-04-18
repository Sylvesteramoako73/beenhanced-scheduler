import base64
import logging
import time

import requests

from config import INSTAGRAM_ACCESS_TOKEN, INSTAGRAM_USER_ID, IMGBB_API_KEY

logger = logging.getLogger(__name__)

GRAPH_API = "https://graph.facebook.com/v19.0"


def post_image(image_path: str, caption: str) -> str | None:
    image_url = _upload_to_imgbb(image_path)
    if not image_url:
        return None

    resp = requests.post(
        f"{GRAPH_API}/{INSTAGRAM_USER_ID}/media",
        params={
            "image_url": image_url,
            "caption": caption,
            "access_token": INSTAGRAM_ACCESS_TOKEN,
        },
    )
    if not resp.ok:
        logger.error(f"Instagram create container failed: {resp.text}")
        return None

    creation_id = resp.json().get("id")

    pub = requests.post(
        f"{GRAPH_API}/{INSTAGRAM_USER_ID}/media_publish",
        params={"creation_id": creation_id, "access_token": INSTAGRAM_ACCESS_TOKEN},
    )
    if not pub.ok:
        logger.error(f"Instagram publish failed: {pub.text}")
        return None

    post_id = pub.json().get("id")
    logger.info(f"Posted image to Instagram: {post_id}")
    return post_id


def post_reel(video_path: str, caption: str) -> str | None:
    import os

    file_size = os.path.getsize(video_path)

    init = requests.post(
        f"{GRAPH_API}/{INSTAGRAM_USER_ID}/media",
        params={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "access_token": INSTAGRAM_ACCESS_TOKEN,
        },
        json={"file_size": file_size},
    )
    if not init.ok:
        logger.error(f"Instagram reel init failed: {init.text}")
        return None

    data = init.json()
    upload_url = data.get("uri")
    creation_id = data.get("id")

    with open(video_path, "rb") as f:
        upload = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {INSTAGRAM_ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=f,
        )
    if upload.status_code not in (200, 201):
        logger.error(f"Instagram reel upload failed: {upload.text}")
        return None

    # Wait for processing
    time.sleep(15)

    pub = requests.post(
        f"{GRAPH_API}/{INSTAGRAM_USER_ID}/media_publish",
        params={"creation_id": creation_id, "access_token": INSTAGRAM_ACCESS_TOKEN},
    )
    if not pub.ok:
        logger.error(f"Instagram reel publish failed: {pub.text}")
        return None

    post_id = pub.json().get("id")
    logger.info(f"Posted Reel to Instagram: {post_id}")
    return post_id


def _upload_to_imgbb(image_path: str) -> str | None:
    if not IMGBB_API_KEY:
        logger.error("IMGBB_API_KEY not configured")
        return None

    with open(image_path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")

    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={"key": IMGBB_API_KEY, "image": image_b64, "expiration": 600},
    )
    if not resp.ok:
        logger.error(f"imgbb upload failed: {resp.text}")
        return None

    return resp.json()["data"]["url"]
