"""Reconstruct the InZOB wordmark logo (from inzob.com's coded header) as PNG/SVG.

The site renders the logo in React (no logo file exists to download), so we rebuild
it from the exact geometry/colors in their bundle:
  i(dotless) + glowing teal dot · n · z(teal, larger) + heartbeat pulse · o · b
  tagline: HEALTHCARE POWERED BY AI
Fonts: Nunito ExtraBold (wordmark), Inter SemiBold (tagline).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

BRAND = Path(__file__).resolve().parent.parent / "assets" / "brand"
FONTS = BRAND / "fonts"

# Colours straight from the site.
WHITE = (241, 245, 249, 255)   # hsl(210 40% 96%)
TEAL = (0, 212, 255, 255)      # #00D4FF
GREY = (108, 129, 157, 255)    # hsl(214 20% 52%)
DARK = (5, 13, 27, 255)        # #050D1B

T = 10  # scale (site base unit). Bigger = crisper.
MAIN_FS = 24 * T               # i n o b
Z_FS = 26 * T                  # z (slightly larger)
DOT_D = 5 * T
HB_W, HB_H = 14 * T, 11 * T
Z_MARGIN = 14 * T              # reserved gap after z (heartbeat sits here)
TAG_FS = round(8.5 * T)
HB_STROKE = round(1.8 * T)

# Heartbeat path in its 14x11 viewBox, scaled by T.
HB_PATH = [(0, 8), (3, 8), (4.5, 3.5), (7, 11), (9, 8), (14, 8)]


def _font(path: Path, px: int, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(path), px)
    try:
        f.set_variation_by_axes([weight])  # variable font -> pin weight
    except Exception:
        pass
    return f


def _glow(size, draw_fn, blur: int) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def render() -> Image.Image:
    nun = _font(FONTS / "Nunito-ExtraBold.ttf", MAIN_FS, 800)
    nun_z = _font(FONTS / "Nunito-ExtraBold.ttf", Z_FS, 800)
    inter = _font(FONTS / "Inter-SemiBold.ttf", TAG_FS, 600)

    W, H = 26 * MAIN_FS, 12 * MAIN_FS          # generous canvas, cropped later
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    base_y = int(4.2 * MAIN_FS)                # wordmark baseline
    x = int(0.4 * MAIN_FS)                     # left padding

    def put(ch, font, fill, cx):
        d.text((cx, base_y), ch, font=font, fill=fill, anchor="ls")
        return cx + font.getlength(ch)

    # i (dotless) · n
    i_x0 = x
    x = put("ı", nun, WHITE, x)
    i_cx = (i_x0 + x) / 2
    x = put("n", nun, WHITE, x)
    # z (teal, larger)
    z_x0 = x
    x = put("z", nun_z, TEAL, x)
    z_right = x
    # gap for heartbeat, then o b
    x = z_right + Z_MARGIN
    x = put("o", nun, WHITE, x)
    x = put("b", nun, WHITE, x)
    word_right = x

    # --- glowing dot above the dotless i ---
    asc = nun.getmetrics()[0]
    i_top = base_y - asc * 0.62                 # near top of x-height stem
    dot_box = [i_cx - DOT_D / 2, i_top - DOT_D, i_cx + DOT_D / 2, i_top]
    img.alpha_composite(_glow((W, H), lambda g: g.ellipse(dot_box, fill=(0, 212, 255, 230)), DOT_D))
    d.ellipse(dot_box, fill=TEAL)

    # --- heartbeat pulse to the right of z ---
    hb_bottom = base_y - 5 * T
    hb_left = z_right + 2 * T
    pts = [(hb_left + px * T, hb_bottom - (HB_H - py * T)) for px, py in HB_PATH]
    img.alpha_composite(_glow((W, H), lambda g: g.line(pts, fill=(0, 212, 255, 255),
                                                        width=HB_STROKE, joint="curve"), 3 * T))
    d.line(pts, fill=TEAL, width=HB_STROKE, joint="curve")

    # --- tagline: HEALTHCARE POWERED BY AI (letter-spaced) ---
    tag_y = base_y + int(1.4 * T) + TAG_FS
    track = 0.13 * TAG_FS
    tx = i_x0
    for ch in "HEALTHCARE POWERED BY ":
        d.text((tx, tag_y), ch, font=inter, fill=GREY, anchor="ls")
        tx += inter.getlength(ch) + track
    for ch in "AI":
        d.text((tx, tag_y), ch, font=inter, fill=TEAL, anchor="ls")
        tx += inter.getlength(ch) + 0.10 * TAG_FS

    # crop to content + padding
    bbox = img.getbbox()
    pad = int(0.5 * MAIN_FS)
    crop = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
            min(W, bbox[2] + pad), min(H, bbox[3] + pad))
    return img.crop(crop)


def main() -> None:
    BRAND.mkdir(parents=True, exist_ok=True)
    logo = render()
    transparent = BRAND / "inzob-logo.png"
    logo.save(transparent)
    print("wrote", transparent, logo.size)

    # dark-background variant (matches the site header)
    dark = Image.new("RGBA", logo.size, DARK)
    dark.alpha_composite(logo)
    dark_path = BRAND / "inzob-logo-dark.png"
    dark.convert("RGB").save(dark_path)
    print("wrote", dark_path, dark.size)


if __name__ == "__main__":
    main()
