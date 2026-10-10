"""Research engine — keeps the content strategy grounded in reality.

Two sources, both refreshed on the strategy cadence (every ~15 days), NOT daily:
  1. gather_trends()  — live web search (OpenAI Responses API + web_search tool)
     for recent, citable developments relevant to InZOB's audiences.
  2. crawl_site()     — fetches inzob.com and extracts the current feature/content
     list, so the strategy stays in sync as the product ships.

Everything returned carries a source URL where possible; the strategist and the
guardrails refuse to post claims that aren't grounded here.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import date

import requests
from openai import OpenAI

from config import config

log = logging.getLogger("smai.research")


def _client() -> OpenAI:
    return OpenAI(api_key=config.OPENAI_API_KEY)


def _extract_json(text: str):
    """Pull the first JSON array/object out of an LLM response."""
    text = text.strip()
    # Strip ```json fences if present.
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start = min(
        (i for i in (text.find("["), text.find("{")) if i != -1),
        default=-1,
    )
    if start == -1:
        raise ValueError("No JSON found in response")
    # Find matching end by trying to decode progressively from the end.
    for end in range(len(text), start, -1):
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            continue
    raise ValueError("Could not parse JSON from response")


def gather_trends(brand: dict, today: date | None = None) -> dict:
    """Web-search recent, citable developments relevant to InZOB's audiences.

    Returns {"generated": iso, "items": [{headline, summary, source_url,
    audience, theme_fit, value_angle}]}.
    """
    today = today or date.today()
    name = brand.get("brand_name", "the brand")
    prompt = f"""You are the research analyst for {name}, an AI clinic platform for
Indian healthcare ({brand.get('tagline', '')}).

Search the web for RECENT (last ~60 days, today is {today.isoformat()}) news,
studies, and developments that would make {name}'s social posts informative and
credible for TWO audiences: (a) doctors, (b) clinic founders/owners.

Focus on themes the brand cares about:
- Using AI to improve clinic productivity and save staff time
- Cutting cost and increasing profitability / getting more patients
- Advancing treatment quality and clinical decision support
- AI/digital health policy, adoption, and trends in India specifically
- PROBLEM DATA: hard statistics that validate the pain doctors/clinics feel - e.g.
  hours/day lost to admin and documentation, physician burnout rates, patient load per
  doctor in India, missed follow-ups, revenue leakage, no-show rates. These let posts
  open by proving the problem with a real number.

Return ONLY a JSON array of 6-10 objects, each:
{{
  "headline": "short factual headline",
  "summary": "2 sentences, neutral and accurate",
  "source_url": "the URL you found it at",
  "source_name": "publication",
  "date": "approx publish date if known else ''",
  "audience": "doctors | founders | both",
  "theme_fit": "Information | Research | Quiz | Product Update",
  "value_angle": "productivity | cost-saving | profitability | growth | treatment"
}}
Only include items you actually found a real source for. No fabrication."""

    try:
        resp = _client().responses.create(
            model=config.OPENAI_RESEARCH_MODEL,
            tools=[{"type": "web_search"}],
            input=prompt,
        )
        items = _extract_json(resp.output_text)
        if isinstance(items, dict):
            items = items.get("items", [])
    except Exception as e:  # noqa: BLE001
        log.warning("Trend research failed (%s); continuing with no fresh trends.", e)
        items = []

    out = {"generated": today.isoformat(), "items": items}
    config.TRENDS_FILE.write_text(json.dumps(out, indent=2), encoding="utf-8")
    log.info("Gathered %d trend items.", len(items))
    return out


def research_hashtags(brand: dict) -> dict:
    """Research a TIERED hashtag set for discovery, not one flat list.

    Mixing big-reach tags with niche + local + community tags is what actually
    surfaces a new account to new audiences. Saved to knowledge/hashtags.json.
    """
    name = brand.get("brand_name", "the brand")
    prompt = f"""You are a social growth strategist for {name}, an AI clinic platform
for Indian healthcare. Propose hashtags that help a NEW account get discovered by
doctors and clinic founders in India. Return ONLY JSON:
{{
  "broad":     [8 high-volume healthcare/AI tags, no '#'],
  "niche":     [10 specific tags: clinic ops, EMR, clinical AI, etc., no '#'],
  "local":     [6 India/region tags, e.g. IndianHealthcare, DigitalIndia, no '#'],
  "community": [4 tags doctors/founders actually follow, no '#']
}}
Lowercase-insensitive, real tags people search, no spaces. No '#' prefix."""
    try:
        resp = _client().chat.completions.create(
            model=config.OPENAI_TEXT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=700,
        )
        data = _extract_json(resp.choices[0].message.content)
        if not isinstance(data, dict):
            data = {}
    except Exception as e:  # noqa: BLE001
        log.warning("Hashtag research failed (%s).", e)
        data = {}
    data["generated"] = date.today().isoformat()
    (config.KNOWLEDGE_DIR / "hashtags.json").write_text(
        json.dumps(data, indent=2), encoding="utf-8")
    return data


def _fetch_site_text(url: str) -> str:
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 InZOB-bot"})
    r.raise_for_status()
    html = r.text
    # Crude tag strip — enough for feature extraction by the LLM.
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text[:12000]


def crawl_site(brand: dict, url: str | None = None) -> dict:
    """Fetch inzob.com and extract the current features/content; flag what's new.

    Returns {"generated": iso, "features": [...], "new_features": [...], "error": ?}.
    """
    url = url or config.INZOB_SITE_URL
    prev = {}
    if config.SITE_FILE.exists():
        try:
            prev = json.loads(config.SITE_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            prev = {}

    try:
        text = _fetch_site_text(url)
    except Exception as e:  # noqa: BLE001
        log.warning("Could not fetch %s (%s); keeping previous site snapshot.", url, e)
        return prev or {"generated": "", "features": [], "new_features": [], "error": str(e)}

    prompt = f"""From this text scraped from {url} (an AI clinic platform), extract the
distinct PRODUCT FEATURES / capabilities and notable content offerings. Return ONLY
a JSON array of short feature names (3-8 words each), deduplicated. No marketing
fluff, just concrete capabilities.

TEXT:
{text}"""
    try:
        resp = _client().chat.completions.create(
            model=config.OPENAI_TEXT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800,
        )
        features = _extract_json(resp.choices[0].message.content)
        if not isinstance(features, list):
            features = []
        features = [str(f).strip() for f in features if str(f).strip()]
    except Exception as e:  # noqa: BLE001
        log.warning("Feature extraction failed (%s).", e)
        features = prev.get("features", [])

    prev_set = {f.lower() for f in prev.get("features", [])}
    new_features = [f for f in features if f.lower() not in prev_set]

    out = {
        "generated": date.today().isoformat(),
        "url": url,
        "features": features,
        "new_features": new_features if prev_set else [],
    }
    config.SITE_FILE.write_text(json.dumps(out, indent=2), encoding="utf-8")
    if out["new_features"]:
        log.info("Detected %d NEW site features: %s", len(out["new_features"]), out["new_features"])
    return out
