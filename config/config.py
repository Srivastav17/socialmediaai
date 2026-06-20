"""Central configuration: environment variables, brand profile, paths, logging.

Everything that the rest of the app needs to know about *this deployment* lives
here, so the other modules stay free of os.getenv / path juggling.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- Paths ---
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "output"
IMAGES_DIR = OUTPUT_DIR / "images"
LOGS_DIR = BASE_DIR / "logs"
BRAND_FILE = BASE_DIR / "brand.json"

for _d in (IMAGES_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# --- API keys / IDs (read from .env) ---
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
META_PAGE_ACCESS_TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN", "")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv(
    "GOOGLE_SERVICE_ACCOUNT_FILE", str(BASE_DIR / "service_account.json")
)

# --- Models ---
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-4-8")
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "gpt-image-1")
IMAGE_SIZE = os.getenv("IMAGE_SIZE", "1024x1024")

# Meta Graph API version — bump when Meta deprecates.
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v21.0")


def load_brand() -> dict:
    """Load the brand profile from brand.json."""
    with open(BRAND_FILE, encoding="utf-8") as f:
        return json.load(f)


def image_path_for(d: date) -> Path:
    """Deterministic image path for a given day, e.g. output/images/post-2026-06-20.png."""
    return IMAGES_DIR / f"post-{d.isoformat()}.png"


_LOG_CONFIGURED = False


def configure_logging() -> logging.Logger:
    """Configure the 'smai' logger once (file + console). Returns the root app logger."""
    global _LOG_CONFIGURED
    logger = logging.getLogger("smai")
    if not _LOG_CONFIGURED:
        logger.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

        file_handler = logging.FileHandler(LOGS_DIR / "run.log", encoding="utf-8")
        file_handler.setFormatter(fmt)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(fmt)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        _LOG_CONFIGURED = True
    return logger
