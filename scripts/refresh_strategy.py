"""Refresh the content strategy + calendar (run every ~15 days).

    research (web trends + inzob.com features) -> strategist (15-day calendar)

Outputs strategy/calendar.json and strategy/strategy.md. Safe to run anytime;
it does not generate images or publish anything.

    .venv\\Scripts\\python.exe scripts\\refresh_strategy.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import config  # noqa: E402
from modules import research, strategist  # noqa: E402


def run() -> dict:
    log = config.configure_logging()
    brand = config.load_brand()
    log.info("Refreshing strategy for %s ...", brand.get("brand_name"))

    trends = research.gather_trends(brand)
    log.info("  trends: %d items", len(trends.get("items", [])))

    tags = research.research_hashtags(brand)
    log.info("  hashtags: %d niche tags", len(tags.get("niche", [])))

    site = research.crawl_site(brand)
    log.info("  site features: %d (%d new)",
             len(site.get("features", [])), len(site.get("new_features", [])))

    calendar = strategist.build_calendar(brand, trends, site, start=date.today())
    log.info("Calendar: %d posts, %s -> %s",
             len(calendar["slots"]), calendar["cycle_start"], calendar["cycle_end"])
    print(f"\n[ OK ] Strategy refreshed. {len(calendar['slots'])} posts planned "
          f"({calendar['cycle_start']} -> {calendar['cycle_end']}).")
    print(f"       See {config.STRATEGY_FILE}")
    return calendar


if __name__ == "__main__":
    run()
