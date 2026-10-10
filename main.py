"""Daily job — generate today's post as a DRAFT (never publishes).

    Read calendar -> if today is a posting day -> generate caption + image
    -> save as a Draft awaiting approval in the dashboard.

Publishing is a separate, human-approved step (the dashboard's Approve & Post
button, or scripts/publish_approved.py). Run this once per day from a scheduler.
"""
from __future__ import annotations

import json
from datetime import date

from config import config
from modules import drafts, pipeline


def run() -> None:
    log = config.configure_logging()
    today = date.today()
    log.info("===== Daily draft run: %s =====", today.isoformat())

    if not config.CALENDAR_FILE.exists():
        log.warning("No calendar yet. Run scripts/refresh_strategy.py first.")
        return

    calendar = json.loads(config.CALENDAR_FILE.read_text(encoding="utf-8"))
    slot = next((s for s in calendar.get("slots", []) if s["date"] == today.isoformat()), None)
    if not slot:
        log.info("No post scheduled for today (%s). Nothing to do.", today.isoformat())
        return

    did = drafts.draft_id(slot["date"], slot["theme"])
    existing = drafts.load(did)
    if existing and existing.get("status") in ("approved", "posted"):
        log.info("Draft %s already %s; skipping.", did, existing["status"])
        return

    brand = config.load_brand()
    fmt = slot.get("format", "image")
    draft = pipeline.generate_in_format(brand, slot, fmt)
    log.info("Draft '%s' ready for approval (theme=%s, audience=%s, format=%s).",
             draft["id"], draft["theme"], draft["audience"], fmt)
    log.info("===== Done. Review & approve it in the dashboard. =====")


if __name__ == "__main__":
    run()
