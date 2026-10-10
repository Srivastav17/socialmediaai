"""Strategist — turns research + brand into a dated content calendar.

Computes the posting schedule (e.g. 3/week on Mon/Wed/Fri over 15 days), assigns
a theme to each slot (Product Update guaranteed weekly; Information/Research/Quiz
rotate), then asks the LLM to fill each slot with a grounded angle, audience, key
points, and a source — drawing on the trends and site features from research.py.

Output: strategy/calendar.json (machine) + strategy/strategy.md (human).
"""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta

from openai import OpenAI

from config import config

log = logging.getLogger("smai.strategist")

SLOT_SCHEMA = {
    "type": "object",
    "properties": {
        "slots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "theme": {"type": "string"},
                    "audience": {"type": "string"},
                    "title": {"type": "string"},
                    "angle": {"type": "string"},
                    "key_points": {"type": "array", "items": {"type": "string"}},
                    "value_angle": {"type": "string"},
                    "source_url": {"type": "string"},
                    "source_name": {"type": "string"},
                    "quiz_question": {"type": "string"},
                    "quiz_answer": {"type": "string"},
                    "format": {"type": "string"},  # image | image_reel | hybrid | ai_video
                    "style": {"type": "string"},   # standard | fomo
                    "problem_stat": {"type": "string"},  # data validating the pain point
                },
                "required": [
                    "date", "theme", "audience", "title", "angle", "key_points",
                    "value_angle", "source_url", "source_name",
                    "quiz_question", "quiz_answer", "format", "style", "problem_stat",
                ],
                "additionalProperties": False,
            },
        }
    },
    "required": ["slots"],
    "additionalProperties": False,
}


def posting_dates(start: date, days: int, weekdays: list[int]) -> list[date]:
    """Dates within [start, start+days) that fall on the configured weekdays."""
    return [
        start + timedelta(days=i)
        for i in range(days)
        if (start + timedelta(days=i)).weekday() in weekdays
    ]


def assign_themes(dates: list[date]) -> list[tuple[date, str]]:
    """Assign a theme per date. Product Update + Information weekly; Research and
    Quiz alternate week to week so all four themes appear over a cycle."""
    by_week: dict = {}
    for d in dates:
        by_week.setdefault(d.isocalendar()[:2], []).append(d)

    out: list[tuple[date, str]] = []
    for wi, (_, wk_dates) in enumerate(sorted(by_week.items())):
        third = "Research" if wi % 2 == 0 else "Quiz"
        # Per-week menu (cycles if a week has more slots than themes).
        menu = ["Information", "Product Update", third]
        for i, d in enumerate(sorted(wk_dates)):
            out.append((d, menu[i % len(menu)]))
    return out


def build_calendar(brand: dict, trends: dict, site: dict, start: date | None = None) -> dict:
    """Generate the full calendar grounded in research. Returns the calendar dict."""
    start = start or date.today()
    dates = posting_dates(start, config.CALENDAR_DAYS, config.POSTING_WEEKDAYS)
    themed = assign_themes(dates)

    plan = [{"date": d.isoformat(), "theme": t} for d, t in themed]
    trend_items = trends.get("items", [])
    features = site.get("features", []) or brand.get("products", [])

    # Learn from what has actually performed (empty for new pages).
    try:
        from modules import analytics
        perf = analytics.performance_brief()
    except Exception:  # noqa: BLE001
        perf = "No performance data yet."

    prompt = f"""You are the head of content for {brand.get('brand_name')}
({brand.get('tagline')}). Voice: {brand.get('tone')}.

Plan one social post per slot below. For EACH slot, fill in:
- audience: pick ONE of {[a['name'] for a in brand.get('audiences', [])]} that fits the theme
- title: a short internal label
- angle: ONE specific, knowledgeable, rational point the post should make. Tie it to a
  value the audience cares about: productivity, cost-saving, profitability, growth, or
  better treatment.
- key_points: 2-3 concrete, accurate talking points (no fabricated stats)
- value_angle: one of productivity | cost-saving | profitability | growth | treatment
- source_url / source_name: if the angle uses a news/research item below, cite it; else ""
- quiz_question / quiz_answer: ONLY for theme "Quiz" (else ""). The answer MUST be
  factual and verifiable; prefer answers grounded in the brand proof points or a source.
- format: pick the post format using social-media best practice AND cost-awareness:
    "image"      = a single static image (cheapest; good for simple Information/Quiz).
    "image_reel" = a narrated multi-slide video from images (great reach, low cost;
                   ideal for data/Research/Information that benefits from motion+voice).
    "hybrid"     = a cinematic AI-video hook + image slides (high impact; use for
                   Product Update and big awareness/hook posts).
    "ai_video"   = every slide is AI video (most cinematic but EXPENSIVE; reserve for
                   rare hero posts only - at most one per cycle).
  Reels/video out-reach static posts, so favor image_reel for most; sprinkle hybrid for
  standout posts; use image for the simplest; use ai_video sparingly.
- problem_stat: a CONCRETE, REAL data point that validates the PAIN this audience feels
  (e.g. doctor admin burden, documentation time, patient load, missed follow-ups, revenue
  leakage). Prefer a number from the research items below or a well-established industry
  fact; cite it in source_name/source_url when it comes from a source. NEVER invent a
  statistic — if you have no real number, describe the problem qualitatively instead.
  The post should OPEN by validating this problem, THEN position InZOB as the answer.
- style: "fomo" for 1-2 posts per cycle that create genuine urgency — competitive/early-
  mover framing ("clinics adopting AI now are pulling ahead", "don't get left behind"),
  grounded in real adoption trends, never fear-mongering or fake scarcity. Else "standard".

THEMES mean:
- Information: teach the audience something useful about using AI in clinics.
- Research: reference a recent study/news item (cite it) and what it means for clinics.
- Quiz: an engaging question with a correct, verifiable answer.
- Product Update: highlight a real InZOB feature (from the feature list).

Rules: be informative and rational, never hypey. Only claim things supported by the
brand proof points, the feature list, or a cited source. No medical advice. India-first.

PERFORMANCE SO FAR (lean into what works, vary what doesn't):
{perf}

BRAND PILLARS: {[p['name'] for p in brand.get('content_pillars', [])]}
PROOF POINTS: {brand.get('proof_points', [])}
INZOB FEATURES: {features}
RECENT RESEARCH/NEWS (use for Research/Information, cite source_url):
{json.dumps(trend_items, indent=2)[:4000]}

SLOTS TO FILL (keep the same date+theme):
{json.dumps(plan, indent=2)}

Return JSON {{"slots": [...]}} with one object per slot, same order."""

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.OPENAI_TEXT_MODEL,
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "calendar", "schema": SLOT_SCHEMA, "strict": True},
        },
    )
    slots = json.loads(resp.choices[0].message.content)["slots"]

    calendar = {
        "generated": date.today().isoformat(),
        "cycle_start": start.isoformat(),
        "cycle_end": (start + timedelta(days=config.CALENDAR_DAYS - 1)).isoformat(),
        "posts_per_week": config.POSTS_PER_WEEK,
        "trends_used": trends.get("generated", ""),
        "site_features_count": len(features),
        "new_features": site.get("new_features", []),
        "slots": slots,
    }
    config.CALENDAR_FILE.write_text(json.dumps(calendar, indent=2), encoding="utf-8")
    _write_strategy_md(brand, calendar, trends, site)
    log.info("Built calendar with %d slots (%s to %s).",
             len(slots), calendar["cycle_start"], calendar["cycle_end"])
    return calendar


def _write_strategy_md(brand: dict, calendar: dict, trends: dict, site: dict) -> None:
    lines = [
        f"# {brand.get('brand_name')} — Content Strategy",
        "",
        f"_Generated {calendar['generated']} · cycle {calendar['cycle_start']} → "
        f"{calendar['cycle_end']} · {calendar['posts_per_week']} posts/week_",
        "",
        "## Approach",
        f"- Voice: {brand.get('tone')}",
        "- Themes rotate: **Information · Research · Quiz · Product Update** "
        "(Product Update guaranteed weekly).",
        "- Every post grounded in brand proof points, real features, or a cited source.",
        "- Audiences: " + ", ".join(a["name"] for a in brand.get("audiences", [])),
        "",
    ]
    if site.get("new_features"):
        lines += ["## 🆕 New features detected on inzob.com",
                  *[f"- {f}" for f in site["new_features"]], ""]
    lines += ["## Calendar", "", "| Date | Theme | Audience | Angle | Source |",
              "|---|---|---|---|---|"]
    for s in calendar["slots"]:
        src = f"[{s['source_name']}]({s['source_url']})" if s.get("source_url") else "—"
        lines.append(
            f"| {s['date']} | {s['theme']} | {s['audience']} | "
            f"{s['angle'].replace('|', '/')} | {src} |"
        )
    lines += ["", "## Research sources used", ""]
    for it in trends.get("items", []):
        lines.append(f"- [{it.get('source_name','source')}]({it.get('source_url','')}) "
                     f"— {it.get('headline','')}")
    config.STRATEGY_FILE.write_text("\n".join(lines), encoding="utf-8")
