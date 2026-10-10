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


# Appended to every image prompt — AI image models render text as garbled
# gibberish, and the brand guardrails forbid on-image patient names/labels.
NO_TEXT_SUFFIX = (
    " Photorealistic, clean and professional. IMPORTANT: do NOT render any text, "
    "words, letters, numbers, captions, signage, UI labels, or logos anywhere in "
    "the image — purely visual, no typography of any kind."
)


def _generate_once(prompt: str, out_path: Path, size: str, quality: str) -> Path:
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    result = client.images.generate(
        model=config.IMAGE_MODEL,
        prompt=prompt + NO_TEXT_SUFFIX,
        size=size,
        quality=quality,
    )
    # gpt-image-1 returns base64-encoded image data.
    b64 = result.data[0].b64_json
    out_path.write_bytes(base64.b64decode(b64))
    log.info("Image saved: %s (size=%s, quality=%s)", out_path, size, quality)
    return out_path


def generate_image(prompt: str, out_path: Path, size: str | None = None,
                   quality: str | None = None) -> Path:
    """Generate an image and write it to out_path. Retries once.

    Defaults to a square, high-quality image; pass size='1024x1536' for a
    vertical reel background so it fills the 9:16 frame with no blurred padding.
    """
    size = size or config.IMAGE_SIZE
    quality = quality or config.IMAGE_QUALITY
    try:
        return _generate_once(prompt, out_path, size, quality)
    except Exception as e:  # noqa: BLE001 - retry on any failure per spec
        log.warning("Image generation failed (%s); retrying once.", e)
        return _generate_once(prompt, out_path, size, quality)
