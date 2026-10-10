"""Local draft store — the dashboard's source of truth.

Each draft is one JSON file under drafts/. A draft moves through:
    draft -> approved -> posted   (or -> discarded)
The Google Sheet is only written when a draft is actually published, so it stays
a clean audit log of what went live.
"""
from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

from config import config

log = logging.getLogger("smai.drafts")

STATUSES = ("draft", "approved", "posted", "discarded")


def draft_id(d: str | date, theme: str) -> str:
    iso = d.isoformat() if isinstance(d, date) else str(d)
    return f"{iso}-{theme.lower().replace(' ', '-')}"


def _path(did: str) -> Path:
    return config.DRAFTS_DIR / f"{did}.json"


def save(draft: dict) -> dict:
    _path(draft["id"]).write_text(json.dumps(draft, indent=2), encoding="utf-8")
    return draft


def load(did: str) -> dict | None:
    p = _path(did)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def exists(did: str) -> bool:
    return _path(did).exists()


def list_drafts(status: str | None = None) -> list[dict]:
    out = []
    for p in sorted(config.DRAFTS_DIR.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if status is None or d.get("status") == status:
            out.append(d)
    out.sort(key=lambda d: (d.get("date", ""), d.get("theme", "")))
    return out


def new_from_slot(slot: dict, content: dict, image_path: str) -> dict:
    """Build a draft record from a calendar slot + generated content + image."""
    did = draft_id(slot["date"], slot.get("theme", "Post"))
    return {
        "id": did,
        "date": slot["date"],
        "theme": slot.get("theme", ""),
        "audience": slot.get("audience", ""),
        "value_angle": slot.get("value_angle", ""),
        "source_url": slot.get("source_url", ""),
        "source_name": slot.get("source_name", ""),
        "slot": slot,
        "topic": content.get("topic", ""),
        "caption": content.get("_caption_final", ""),
        "format": slot.get("format", "image"),
        "image_prompt": content.get("image_prompt", ""),
        "image_path": image_path,
        "image_url": None,
        "is_reel": False,
        "reel_path": None,
        "status": "draft",
        "platforms": {"facebook": None, "instagram": None},
        "posted_at": None,
    }
