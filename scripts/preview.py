"""Dry-run preview: strategy + calendar + today's caption + image.

Generates ONE real post (caption + AI image) using the live OpenAI pipeline,
but publishes NOTHING and writes NOTHING to the Sheet. Use it to sanity-check
brand voice and imagery before going live.

    .venv\\Scripts\\python.exe scripts\\preview.py [days]
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import config  # noqa: E402
from modules import image_generator, planner  # noqa: E402

LINE = "=" * 70


def rotation_for(brand: dict, d: date) -> dict:
    """Replicate the date-based rotation used in config/prompts.py."""
    o = d.toordinal()
    pillars = brand.get("content_pillars") or []
    auds = brand.get("audiences") or []
    hooks = brand.get("hooks") or []
    return {
        "pillar": pillars[o % len(pillars)]["name"] if pillars else "-",
        "audience": auds[o % len(auds)]["name"] if auds else "-",
        "hook": hooks[o % len(hooks)] if hooks else "-",
    }


def show_strategy(brand: dict) -> None:
    print(LINE)
    print(f"STRATEGY — {brand['brand_name']}")
    print(LINE)
    print(f"Tagline : {brand.get('tagline')}")
    print(f"Voice   : {brand.get('tone')}")
    print("\nHow each daily post is built:")
    print("  • One post/day, rotating by date so nothing repeats.")
    print(f"  • Rotates {len(brand.get('content_pillars', []))} content pillars, "
          f"{len(brand.get('audiences', []))} audiences, "
          f"{len(brand.get('hooks', []))} hooks.")
    print("  • Writes to ONE audience per post with their specific angle.")
    print("  • Fact-locked to the proof points (no invented metrics).")
    print("  • Hard guardrails enforced (healthcare-safe):")
    for g in brand.get("guardrails", []):
        print(f"      - {g.split('.')[0]}.")


def show_calendar(brand: dict, days: int) -> None:
    print("\n" + LINE)
    print(f"CONTENT CALENDAR — next {days} days (pillar / audience / hook)")
    print(LINE)
    today = date.today()
    for i in range(days):
        d = today + timedelta(days=i)
        r = rotation_for(brand, d)
        tag = "  <-- generating below" if i == 0 else ""
        print(f"\n{d.isoformat()} ({d:%a}){tag}")
        print(f"  Pillar   : {r['pillar']}")
        print(f"  Audience : {r['audience']}")
        print(f"  Hook     : {r['hook']}")


def show_today(brand: dict) -> None:
    today = date.today()
    print("\n" + LINE)
    print(f"TODAY'S POST — {today.isoformat()} (generating with OpenAI...)")
    print(LINE)

    content = planner.generate_content(brand, today)
    caption = planner.format_caption(content)

    print(f"\nTopic: {content['topic']}\n")
    print("----- CAPTION (as it will be published) -----")
    print(caption)
    print("---------------------------------------------")
    print(f"\nImage prompt:\n  {content['image_prompt']}\n")

    print("Generating image (gpt-image-1)...")
    out = config.image_path_for(today)
    image_generator.generate_image(content["image_prompt"], out)
    print(f"[ OK ] Image saved: {out}")


def main() -> int:
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    brand = config.load_brand()
    show_strategy(brand)
    show_calendar(brand, days)
    show_today(brand)
    print("\n" + LINE)
    print("Preview complete. NOTHING was published or logged to the Sheet.")
    print(LINE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
