"""Brand overlays — stamp the InZOB logo onto generated post images.

The reel pipeline overlays the logo per-slide via ffmpeg; this handles the static
square post image via Pillow, adding a soft shadow so the light wordmark stays
legible on bright backgrounds. No-op (leaves the image untouched) if the logo file
is missing, so generation never breaks on a missing asset.
"""
from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image, ImageFilter

from config import config

log = logging.getLogger("smai.branding")


def stamp_logo(image_path: str | Path, position: str = "bottom",
               width_frac: float = 0.34, margin_frac: float = 0.05) -> None:
    """Composite the brand logo onto an image in place (top or bottom, centred)."""
    if not config.REEL_LOGO.exists():
        log.info("No brand logo at %s; skipping watermark.", config.REEL_LOGO)
        return

    base = Image.open(image_path).convert("RGBA")
    W, H = base.size
    logo = Image.open(config.REEL_LOGO).convert("RGBA")
    lw = int(W * width_frac)
    lh = max(1, round(lw * logo.height / logo.width))
    logo = logo.resize((lw, lh), Image.LANCZOS)

    x = (W - lw) // 2
    m = int(H * margin_frac)
    y = m if position == "top" else H - lh - m

    # Soft drop shadow built from the logo's own alpha, for legibility anywhere.
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    tile = Image.new("RGBA", (lw, lh), (0, 0, 0, 200))
    tile.putalpha(logo.split()[3])
    shadow.paste(tile, (x, y + 4), tile)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))

    base = Image.alpha_composite(base, shadow)
    base.paste(logo, (x, y), logo)
    base.convert("RGB").save(image_path)
    log.info("Stamped brand logo onto %s", image_path)
