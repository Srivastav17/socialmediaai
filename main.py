"""Entry point - runs the full daily pipeline once.

    Generate content -> Generate image -> Save to Sheets -> Publish -> Log result

Designed to be invoked once per day by a scheduler (cron / Windows Task
Scheduler). Publishing failures are recorded as 'Failed' in the sheet but never
crash the run.
"""
from __future__ import annotations

from datetime import date

from config import config
from modules import image_generator, planner, publisher, sheets


def run() -> None:
    log = config.configure_logging()
    today = date.today()
    log.info("===== Run start: %s =====", today.isoformat())

    brand = config.load_brand()

    # 1. Content (retries once internally).
    content = planner.generate_content(brand, today)
    caption = planner.format_caption(content)

    # 2. Image (retries once internally).
    image_path = config.image_path_for(today)
    image_generator.generate_image(content["image_prompt"], image_path)

    # 3. Host the image on Drive (needed for Instagram) + record a Draft row.
    image_url = None
    try:
        image_url = sheets.upload_image_to_drive(image_path, image_path.name)
    except Exception as e:  # noqa: BLE001
        log.error("Drive upload failed (%s); Instagram will be skipped.", e)

    row = sheets.append_row(
        today, content["topic"], caption, image_url or str(image_path), status="Draft"
    )

    # 4. Publish to each platform independently; collect failures.
    failures: list[str] = []

    try:
        publisher.publish_facebook(caption, image_path=image_path, image_url=image_url)
    except Exception as e:  # noqa: BLE001
        log.error("Facebook publish failed: %s", e)
        failures.append("facebook")

    if image_url:
        try:
            publisher.publish_instagram(caption, image_url)
        except Exception as e:  # noqa: BLE001
            log.error("Instagram publish failed: %s", e)
            failures.append("instagram")
    else:
        failures.append("instagram (no public image url)")

    # 5. Final status + log.
    status = "Published" if not failures else "Failed"
    try:
        sheets.update_status(row, status)
    except Exception as e:  # noqa: BLE001
        log.error("Could not update sheet status: %s", e)

    log.info("===== Run end: %s (failures: %s) =====", status, failures or "none")


if __name__ == "__main__":
    run()
