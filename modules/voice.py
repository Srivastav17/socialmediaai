"""Voiceover (TTS) for reels.

Default backend is OpenAI (gpt-4o-mini-tts) steered toward an Indian-English
accent via the `instructions` field — works with the OpenAI key you already have.
Set TTS_PROVIDER=google to use Google Cloud's en-IN neural voices for a more
authentic Indian accent (requires enabling the Cloud Text-to-Speech API).
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
from pathlib import Path

from openai import OpenAI

from config import config

log = logging.getLogger("smai.voice")


# The brand is SPOKEN as "in job" (इन् जॉब) — even though it's spelled InZOB.
# Simplest reliable method: swap the spelling for the spoken words before TTS.
# On-screen text always keeps "InZOB". Tweak via BRAND_SPOKEN in .env.
_BRAND_RE = re.compile(r"\bin[\s-]?zob\b", re.IGNORECASE)


def _fix_pronunciation(text: str) -> str:
    return _BRAND_RE.sub(config.BRAND_SPOKEN, text)


def audio_duration(path: str | Path) -> float:
    """Seconds of an audio/video file, via ffprobe (0.0 on failure)."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True,
        )
        return float(out.stdout.strip())
    except Exception:  # noqa: BLE001
        return 0.0


def _openai_tts(text: str, out_path: Path) -> Path:
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice=config.TTS_VOICE,
        input=_fix_pronunciation(text),
        instructions=config.TTS_INSTRUCTIONS,
    ) as resp:
        resp.stream_to_file(str(out_path))
    return out_path


def _google_tts(text: str, out_path: Path) -> Path:
    from google.cloud import texttospeech  # lazy import
    from google.oauth2.service_account import Credentials

    creds = Credentials.from_service_account_file(config.GOOGLE_SERVICE_ACCOUNT_FILE)
    client = texttospeech.TextToSpeechClient(credentials=creds)
    resp = client.synthesize_speech(
        input=texttospeech.SynthesisInput(text=_fix_pronunciation(text)),
        voice=texttospeech.VoiceSelectionParams(
            language_code="en-IN", name=config.GOOGLE_TTS_VOICE),
        audio_config=texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=config.TTS_RATE,
            pitch=config.TTS_PITCH,
        ),
    )
    out_path.write_bytes(resp.audio_content)
    return out_path


def synthesize(text: str, out_path: str | Path) -> Path:
    """Render `text` to an MP3 at out_path using the configured provider."""
    out_path = Path(out_path)
    if config.TTS_PROVIDER == "google":
        try:
            return _google_tts(text, out_path)
        except Exception as e:  # noqa: BLE001
            log.warning("Google TTS failed (%s); falling back to OpenAI.", e)
    return _openai_tts(text, out_path)
