"""Real product assets — feature screenshots + demo videos.

Lets the content engine use authentic InZOB material (real UI screenshots with
legible text, real demo footage) instead of only AI-generated visuals. Sourced
from config.DEMO_ASSETS_DIR (see .env DEMO_ASSETS_DIR).
"""
from __future__ import annotations

import re

from config import config

_VIDEO_EXTS = (".mp4", ".webm", ".mov")


def _label(stem: str) -> str:
    """'05-preconsult-summary' -> 'Preconsult summary'."""
    s = re.sub(r"^\d+[-_]?", "", stem)
    return s.replace("-", " ").replace("_", " ").strip().capitalize() or stem


def screenshots() -> list[dict]:
    d = config.DEMO_ASSETS_DIR / "shots"
    if not d.exists():
        return []
    return [{"file": p.name, "path": p, "label": _label(p.stem)}
            for p in sorted(d.glob("*.png")) + sorted(d.glob("*.jpg"))]


def videos() -> list[dict]:
    d = config.DEMO_ASSETS_DIR
    if not d.exists():
        return []
    out = []
    for p in sorted(d.iterdir()):
        if p.suffix.lower() in _VIDEO_EXTS:
            out.append({"file": p.name, "path": p, "label": _label(p.stem)})
    return out


def screenshot_catalog() -> list[dict]:
    """Compact list (filename + feature label) for the LLM to choose from."""
    return [{"file": s["file"], "feature": s["label"]} for s in screenshots()]


def resolve_screenshot(name: str | None):
    """Return the Path for a screenshot filename, or None if missing/blank."""
    if not name:
        return None
    p = config.DEMO_ASSETS_DIR / "shots" / name
    return p if p.exists() else None
