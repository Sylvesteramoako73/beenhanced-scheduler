import logging
import os

import pytz
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import instagram_client
import tiktok_client
from branding import brand_image, brand_video
from caption_generator import generate_caption
from database import (
    add_file, get_next_queued, init_db, is_file_known, mark_failed, mark_posted,
)
from drive_client import download_file, guess_mime, is_video_mime, list_new_files

logger = logging.getLogger(__name__)

UK_TZ = pytz.timezone("Europe/London")


def sync_drive():
    logger.info("Syncing Google Drive folder...")
    files = list_new_files()
    new_count = sum(
        1 for f in files
        if not is_file_known(f["id"]) and add_file(f["id"], f["name"]) is None
    )
    logger.info(f"Added {new_count} new file(s) to queue")


def publish_next():
    logger.info("Checking queue for next post...")
    row = get_next_queued()
    if not row:
        logger.info("Queue is empty — nothing to post")
        return

    post_id, drive_file_id, filename = row
    local_path = branded_path = None

    try:
        local_path = download_file(drive_file_id, filename)
        video = is_video_mime(guess_mime(filename))

        branded_path = brand_video(local_path) if video else brand_image(local_path)
        caption = generate_caption(filename, is_video=video)

        ig_id = tt_id = None
        if video:
            ig_id = instagram_client.post_reel(branded_path, caption)
            tt_id = tiktok_client.post_video(branded_path, caption)
        else:
            ig_id = instagram_client.post_image(branded_path, caption)
            logger.info("TikTok skipped for image posts (video-only API)")

        mark_posted(post_id, ig_id or "", tt_id or "", caption)
        logger.info(f"Posted: {filename}")

    except Exception as e:
        logger.error(f"Failed to post {filename}: {e}")
        mark_failed(post_id)

    finally:
        for path in filter(None, [local_path, branded_path]):
            try:
                os.remove(path)
            except OSError:
                pass


def run_scheduler():
    init_db()
    logger.info("Be Enhanced Social Scheduler starting...")

    scheduler = BlockingScheduler(timezone=UK_TZ)

    # Sync Drive every hour
    scheduler.add_job(sync_drive, "interval", hours=1, id="sync_drive")

    # Post Tue / Thu / Sat at 10:00 and 19:00 UK time
    for day in ("tue", "thu", "sat"):
        for hour in (10, 19):
            scheduler.add_job(
                publish_next,
                CronTrigger(day_of_week=day, hour=hour, minute=0, timezone=UK_TZ),
                id=f"post_{day}_{hour}",
            )

    sync_drive()  # immediate sync on startup
    logger.info("Scheduler running — posts queued for Tue/Thu/Sat at 10:00 & 19:00 UK time")
    scheduler.start()
