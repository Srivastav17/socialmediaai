"""Module 2 - Image Generator.

Turns the image prompt into a PNG via the OpenAI image API. Retries once.
"""
from __future__ import annotations

import base64
import logging
from pathlib import Path

from openai import OpenAI

from config import config

log = logging.getLogger("smai.image")


def _generate_once(prompt: str, out_path: Path) -> Path:
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    result = client.images.generate(
        model=config.IMAGE_MODEL,
        prompt=prompt,
        size=config.IMAGE_SIZE,
    )
    # gpt-image-1 returns base64-encoded image data.
    b64 = result.data[0].b64_json
    out_path.write_bytes(base64.b64decode(b64))
    log.info("Image saved: %s", out_path)
    return out_path


def generate_image(prompt: str, out_path: Path) -> Path:
    """Generate an image for the prompt and write it to out_path. Retries once."""
    try:
        return _generate_once(prompt, out_path)
    except Exception as e:  # noqa: BLE001 - retry on any failure per spec
        log.warning("Image generation failed (%s); retrying once.", e)
        return _generate_once(prompt, out_path)
