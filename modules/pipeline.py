"""Orchestration shared by the daily job and the dashboard.

generate_draft(slot)  -> content + image -> a 'draft' record (nothing published)
publish_draft(draft)  -> Drive upload + FB/IG post + Sheet log -> 'posted'

Keeping both here means main.py and the Streamlit app behave identically.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

from config import config
from modules import branding, drafts, image_generator, linkedin, planner, publisher, reel, sheets

log = logging.getLogger("smai.pipeline")


def generate_draft(brand: dict, slot: dict, with_image: bool = True) -> dict:
    """Generate caption + image for a calendar slot and persist it as a draft."""
    content = planner.generate_from_slot(brand, slot)
    content["_caption_final"] = planner.format_caption(content)

    image_path = ""
    if with_image:
        d = date.fromisoformat(slot["date"])
        out = config.IMAGES_DIR / f"post-{slot['date']}-{slot.get('theme','post').lower().replace(' ','-')}.png"
        image_generator.generate_image(content["image_prompt"], out)
        branding.stamp_logo(out)  # brand the static post image
        image_path = str(out)

    draft = drafts.new_from_slot(slot, content, image_path)
    drafts.save(draft)
    log.info("Draft generated: %s (%s)", draft["id"], draft["theme"])
    return draft


# Post formats the user (or the strategist) can choose, and how each maps to the
# reel builder's video_mode.
FORMATS = {
    "image": "Image",
    "image_reel": "Image Reel",
    "hybrid": "Image + AI Video",
    "ai_video": "AI Video",
}
_VIDEO_MODE = {"image_reel": "none", "hybrid": "hook", "ai_video": "all"}


def generate_in_format(brand: dict, slot: dict, fmt: str = "image") -> dict:
    """Generate a draft in the chosen format and persist it (nothing published)."""
    if fmt not in FORMATS:
        fmt = "image"
    draft = generate_draft(brand, slot, with_image=True)
    draft["format"] = fmt
    if fmt == "image":
        draft["is_reel"] = False
        draft["reel_path"] = None
    else:
        out = reel.build_reel(brand, draft, video_mode=_VIDEO_MODE[fmt])
        draft["reel_path"] = str(out)
        draft["is_reel"] = True
    drafts.save(draft)
    log.info("Draft %s generated as '%s'", draft["id"], FORMATS[fmt])
    return draft


def make_reel(draft: dict, brand: dict | None = None, video_mode: str = "hook") -> dict:
    """Render a narrated reel for an existing draft and mark it a reel."""
    brand = brand or config.load_brand()
    out = reel.build_reel(brand, draft, video_mode=video_mode)
    draft["reel_path"] = str(out)
    draft["is_reel"] = True
    draft["format"] = {"none": "image_reel", "hook": "hybrid", "all": "ai_video"}[video_mode]
    drafts.save(draft)
    log.info("Reel made for %s (%s): %s", draft["id"], video_mode, out)
    return draft


def regenerate(brand: dict, draft: dict, with_image: bool = True) -> dict:
    """Re-generate a draft's content/image from its stored slot, preserving status."""
    fresh = generate_draft(brand, draft["slot"], with_image=with_image)
    fresh["status"] = "draft"
    drafts.save(fresh)
    return fresh


def publish_draft(draft: dict) -> dict:
    """Publish an (approved) draft to FB + IG, log to the Sheet, mark posted.

    Per-platform failures are recorded but don't abort the other platform.
    """
    caption = draft["caption"]
    image_path = Path(draft["image_path"]) if draft.get("image_path") else None
    is_reel = draft.get("is_reel") and draft.get("reel_path") and Path(draft["reel_path"]).exists()
    results = draft.setdefault("platforms", {"facebook": None, "instagram": None})

    if is_reel:
        # Reel: host the video on Drive, then post as IG + FB Reels.
        reel_path = Path(draft["reel_path"])
        video_url = None
        try:
            video_url = sheets.upload_image_to_drive(reel_path, reel_path.name, mimetype="video/mp4")
        except Exception as e:  # noqa: BLE001
            log.error("Reel Drive upload failed (%s); Instagram reel skipped.", e)
        try:
            results["facebook"] = publisher.publish_facebook_reel(caption, reel_path)
        except Exception as e:  # noqa: BLE001
            results["facebook"] = f"FAILED: {e}"
            log.error("Facebook reel failed: %s", e)
        if video_url:
            try:
                results["instagram"] = publisher.publish_instagram_reel(caption, video_url)
            except Exception as e:  # noqa: BLE001
                results["instagram"] = f"FAILED: {e}"
                log.error("Instagram reel failed: %s", e)
        else:
            results["instagram"] = "SKIPPED: no public video url"
    else:
        # Host image on Drive (needed for Instagram).
        image_url = draft.get("image_url")
        if not image_url and image_path and image_path.exists():
            try:
                image_url = sheets.upload_image_to_drive(image_path, image_path.name)
                draft["image_url"] = image_url
            except Exception as e:  # noqa: BLE001
                log.error("Drive upload failed (%s); Instagram will be skipped.", e)

        try:
            results["facebook"] = publisher.publish_facebook(
                caption, image_path=image_path, image_url=image_url)
        except Exception as e:  # noqa: BLE001
            results["facebook"] = f"FAILED: {e}"
            log.error("Facebook publish failed: %s", e)

        if image_url:
            try:
                results["instagram"] = publisher.publish_instagram(caption, image_url)
            except Exception as e:  # noqa: BLE001
                results["instagram"] = f"FAILED: {e}"
                log.error("Instagram publish failed: %s", e)
        else:
            results["instagram"] = "SKIPPED: no public image url"

    # LinkedIn — only if configured (the B2B channel for doctors/founders).
    if config.linkedin_enabled():
        try:
            results["linkedin"] = linkedin.publish_linkedin(caption, image_path)
        except Exception as e:  # noqa: BLE001
            results["linkedin"] = f"FAILED: {e}"
            log.error("LinkedIn publish failed: %s", e)

    ok = lambda v: v and not str(v).startswith(("FAILED", "SKIPPED"))  # noqa: E731
    status_label = "Published" if (ok(results["facebook"]) or ok(results["instagram"])) else "Failed"
    try:
        sheets.append_row(
            date.fromisoformat(draft["date"]), draft.get("topic", ""), caption,
            image_url or draft.get("image_path", ""), status=status_label)
    except Exception as e:  # noqa: BLE001
        log.error("Could not log to Sheet: %s", e)

    draft["status"] = "posted"
    draft["posted_at"] = datetime.now().isoformat(timespec="seconds")
    drafts.save(draft)
    log.info("Published draft %s -> %s", draft["id"], results)
    return draft
