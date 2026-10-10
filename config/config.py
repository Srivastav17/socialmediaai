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
# Research-driven content engine: knowledge (research snapshots) + strategy (calendar).
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
STRATEGY_DIR = BASE_DIR / "strategy"
TRENDS_FILE = KNOWLEDGE_DIR / "trends.json"
SITE_FILE = KNOWLEDGE_DIR / "inzob_site.json"
CALENDAR_FILE = STRATEGY_DIR / "calendar.json"
STRATEGY_FILE = STRATEGY_DIR / "strategy.md"
# Pending/approved/posted drafts (the dashboard's source of truth).
DRAFTS_DIR = BASE_DIR / "drafts"

for _d in (IMAGES_DIR, LOGS_DIR, KNOWLEDGE_DIR, STRATEGY_DIR, DRAFTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# --- API keys / IDs (read from .env) ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
META_PAGE_ACCESS_TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN", "")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv(
    "GOOGLE_SERVICE_ACCOUNT_FILE", str(BASE_DIR / "service_account.json")
)
# OAuth (user) credentials — used for Drive image uploads, because service
# accounts have no Drive storage quota. The Sheet still uses the service account.
GOOGLE_OAUTH_CLIENT_FILE = os.getenv(
    "GOOGLE_OAUTH_CLIENT_FILE", str(BASE_DIR / "client_secret.json")
)
GOOGLE_OAUTH_TOKEN_FILE = os.getenv(
    "GOOGLE_OAUTH_TOKEN_FILE", str(BASE_DIR / "token.json")
)

# --- Models (OpenAI for both text and image) ---
OPENAI_TEXT_MODEL = os.getenv("OPENAI_TEXT_MODEL", "gpt-4o")
# Model used for live web-search research (Responses API + web_search tool).
OPENAI_RESEARCH_MODEL = os.getenv("OPENAI_RESEARCH_MODEL", "gpt-4o")
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "gpt-image-1")
IMAGE_SIZE = os.getenv("IMAGE_SIZE", "1024x1024")
IMAGE_QUALITY = os.getenv("IMAGE_QUALITY", "high")          # low | medium | high
REEL_IMAGE_SIZE = os.getenv("REEL_IMAGE_SIZE", "1024x1536")  # portrait for 9:16 reels

# --- Reel / video (narrated multi-slide reels) ---
TTS_PROVIDER = os.getenv("TTS_PROVIDER", "openai")  # openai | google
TTS_VOICE = os.getenv("TTS_VOICE", "alloy")
TTS_INSTRUCTIONS = os.getenv(
    "TTS_INSTRUCTIONS",
    "Speak in clear English with a natural, warm Indian English accent; "
    "professional, confident, and friendly. Moderate pace.",
)
# Google en-IN voice used when TTS_PROVIDER=google (authentic Indian accent).
GOOGLE_TTS_VOICE = os.getenv("GOOGLE_TTS_VOICE", "en-IN-Neural2-B")
# How the brand name is SPOKEN (spelling stays InZOB on screen). इन् जॉब = "in job".
BRAND_SPOKEN = os.getenv("BRAND_SPOKEN", "in job")
# Voice tone: slightly slower + slightly lower pitch reads as warm/authoritative.
TTS_RATE = float(os.getenv("TTS_RATE", "0.95"))    # 1.0 = normal speed
TTS_PITCH = float(os.getenv("TTS_PITCH", "-1.5"))  # semitones; negative = deeper
# Reel audio mix: voice loud and clear, music an audible bed that ducks under it.
REEL_VOICE_GAIN = float(os.getenv("REEL_VOICE_GAIN", "2.4"))
REEL_MUSIC_GAIN = float(os.getenv("REEL_MUSIC_GAIN", "1.9"))
# Final loudness target (LUFS). -11 is loud, social-media level.
REEL_LOUDNESS = float(os.getenv("REEL_LOUDNESS", "-11"))
# Video encode quality: lower CRF = higher quality (18 is visually high).
REEL_CRF = os.getenv("REEL_CRF", "18")
REEL_PRESET = os.getenv("REEL_PRESET", "medium")
REEL_SLIDES = int(os.getenv("REEL_SLIDES", "5"))
# Hybrid reels: Sora AI-video for the opening hook slide, images for the rest.
REEL_AI_HOOK = os.getenv("REEL_AI_HOOK", "true").lower() == "true"
SORA_MODEL = os.getenv("SORA_MODEL", "sora-2")
SORA_SECONDS = os.getenv("SORA_SECONDS", "4")   # 4 | 8 | 12 (cost scales with this)
SORA_SIZE = os.getenv("SORA_SIZE", "720x1280")  # vertical
REEL_FONT = os.getenv("REEL_FONT", "assets/reel_font.ttf")  # relative (no drive colon)
REEL_MUSIC_FILE = ASSETS_DIR / "music.mp3"  # optional; synth bed used if absent
# Brand logo watermark overlaid on every reel slide (transparent PNG, light wordmark
# for dark/blurred backgrounds). Skipped gracefully if the file is missing.
REEL_LOGO = ASSETS_DIR / "brand" / "inzob-logo.png"
REEL_LOGO_WIDTH = int(os.getenv("REEL_LOGO_WIDTH", "460"))  # px on the 1080-wide frame
REEL_LOGO_Y = int(os.getenv("REEL_LOGO_Y", "70"))           # px from top (top-centre)

# --- Real product assets (screenshots + demo videos) the engine can use ---
# Folder with /shots/*.png feature screenshots and *.mp4 / *.webm demo videos.
DEMO_ASSETS_DIR = Path(os.getenv("DEMO_ASSETS_DIR", r"C:\Users\Tejas\inzob\demo\output"))

# --- Content strategy ---
INZOB_SITE_URL = os.getenv("INZOB_SITE_URL", "https://inzob.com")
# How many posts per week and on which weekdays (0=Mon .. 6=Sun).
POSTS_PER_WEEK = int(os.getenv("POSTS_PER_WEEK", "3"))
POSTING_WEEKDAYS = [int(x) for x in os.getenv("POSTING_WEEKDAYS", "0,2,4").split(",")]
# Days of calendar to plan per strategy refresh (refresh cadence).
CALENDAR_DAYS = int(os.getenv("CALENDAR_DAYS", "15"))
# The four content themes. Product Update is guaranteed weekly; the others rotate.
CONTENT_THEMES = ["Information", "Research", "Quiz", "Product Update"]

# Meta Graph API version — bump when Meta deprecates.
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v21.0")

# --- LinkedIn (optional cross-posting to a Company Page) ---
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_ORG_ID = os.getenv("LINKEDIN_ORG_ID", "")  # numeric Company Page id
# LinkedIn versions the API by YYYYMM and sunsets old ones (~12 months).
# Bump this to a current supported version periodically.
LINKEDIN_API_VERSION = os.getenv("LINKEDIN_API_VERSION", "202606")


def linkedin_enabled() -> bool:
    return bool(LINKEDIN_ACCESS_TOKEN and LINKEDIN_ORG_ID)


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
