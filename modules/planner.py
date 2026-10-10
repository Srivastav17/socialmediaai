"""Module 1 - Content Planner.

Generates the post (topic, caption, CTA, hashtags, image prompt) with OpenAI,
using structured outputs so the result is always valid JSON of the right shape.
Retries once on failure, per the spec.
"""
from __future__ import annotations

import json
import logging
from datetime import date

from openai import OpenAI

from config import config
from config.prompts import build_slot_user_prompt, build_system_prompt, build_user_prompt

log = logging.getLogger("smai.planner")

# Structured-output schema. For OpenAI strict mode every object needs
# additionalProperties:false and every property listed in "required".
POST_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"},
        "caption": {"type": "string"},
        "cta": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "image_prompt": {"type": "string"},
    },
    "required": ["topic", "caption", "cta", "hashtags", "image_prompt"],
    "additionalProperties": False,
}


def _generate_once(brand: dict, user_prompt: str) -> dict:
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.OPENAI_TEXT_MODEL,
        max_tokens=2000,
        messages=[
            {"role": "system", "content": build_system_prompt(brand)},
            {"role": "user", "content": user_prompt},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "post", "schema": POST_SCHEMA, "strict": True},
        },
    )
    message = resp.choices[0].message
    if getattr(message, "refusal", None):
        raise RuntimeError(f"OpenAI declined the request: {message.refusal}")

    data = json.loads(message.content)
    log.info("Generated content. Topic: %s", data.get("topic"))
    return data


def generate_content(brand: dict, today: date) -> dict:
    """Generate one post (date-rotation prompt). Retries once before giving up."""
    prompt = build_user_prompt(brand, today)
    try:
        return _generate_once(brand, prompt)
    except Exception as e:  # noqa: BLE001 - retry on any failure per spec
        log.warning("Content generation failed (%s); retrying once.", e)
        return _generate_once(brand, prompt)


def generate_from_slot(brand: dict, slot: dict) -> dict:
    """Generate one post from a calendar slot (theme-aware). Retries once."""
    prompt = build_slot_user_prompt(brand, slot)
    try:
        return _generate_once(brand, prompt)
    except Exception as e:  # noqa: BLE001 - retry on any failure per spec
        log.warning("Slot generation failed (%s); retrying once.", e)
        return _generate_once(brand, prompt)


# Shared style anchor appended to every slide's bg_prompt so the 5 images read as
# ONE cohesive reel and stay India-first + text-free. Kept here (not in the per-slide
# model output) so the look is guaranteed consistent rather than left to the model.
_REEL_IMAGE_STYLE = (
    "STYLE (apply to every image identically): realistic editorial PHOTOGRAPH, "
    "India-first — Indian clinicians and Indian patients in a real modern Indian clinic; "
    "warm natural daylight, soft shallow depth of field, calm professional mood, "
    "subtle teal accent in the scene. Same lens and lighting on every slide. "
    "STRICTLY NO text, letters, numbers, words, posters, wall art, signage, charts, "
    "labels, logos, or any screen/monitor/phone showing a user interface — the image "
    "must contain zero readable lettering of any kind."
)


REEL_SCRIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "slides": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "headline": {"type": "string"},   # <= ~6 words, shown on screen
                    "narration": {"type": "string"},  # 1-2 sentences, spoken
                    "bg_prompt": {"type": "string"},  # text-free image prompt
                    "screenshot": {"type": "string"}, # real screenshot filename or ""
                    "focus": {"type": "string"},      # where to zoom in the screenshot
                },
                "required": ["headline", "narration", "bg_prompt", "screenshot", "focus"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["slides"],
    "additionalProperties": False,
}


def generate_reel_script(brand: dict, slot: dict, n_slides: int = 5) -> list[dict]:
    """Generate a narrated multi-slide reel script grounded in the slot.

    Slide 1 = hook, middle = one insight/stat each, last = brand + CTA.
    """
    from modules import assets_lib
    audience = slot.get("audience", brand.get("audience", "clinics"))
    _shots_catalog = assets_lib.screenshot_catalog() or "none available"
    src = (f"Cite this source on the relevant slide: {slot.get('source_name')} "
           f"({slot.get('source_url')})." if slot.get("source_url") else "")
    prompt = f"""Write a {n_slides}-slide vertical REEL script for {brand.get('brand_name')}
({brand.get('tagline')}), theme "{slot.get('theme')}", for the audience: {audience}.
Angle: {slot.get('angle')}. {src}

Structure: slide 1 = a punchy HOOK that VALIDATES THE AUDIENCE'S PROBLEM with this real
data point: "{slot.get('problem_stat','')}" (never invent other numbers). Middle slides =
ONE concrete insight or data point each, building to how InZOB solves it. Final slide =
InZOB + a clear call to action.{' This reel must create genuine FOMO - clinics adopting AI are pulling ahead; frame the early-mover advantage and the cost of waiting, credibly.' if slot.get('style') == 'fomo' else ''}

For EACH slide return:
- headline: <= 6 words, punchy, shown ON SCREEN (this is read by viewers).
- narration: 1-2 natural spoken sentences (this is the voiceover; conversational).
- bg_prompt: a photographic background whose SUBJECT VISUALLY ENCODES THIS SLIDE'S
  SPECIFIC POINT, so a viewer instantly connects the image to the headline. Do NOT
  return a generic clinic scene — pick a concrete subject or visual metaphor for the
  exact idea/number in this slide. For example: "save 10 minutes" -> a doctor glancing
  at a wall clock looking calm and unhurried; "11 Indian languages" -> one clinician
  warmly speaking with several patients of visibly different Indian regional backgrounds;
  "12,825 evidence sources" -> a doctor confidently consulting beside a tall stack of
  medical reference books. Make the metaphor match the slide's literal content.
  {_REEL_IMAGE_STYLE}
- screenshot: if a REAL InZOB product screenshot below matches THIS slide's feature,
  set this to its EXACT filename; otherwise "". Real screenshots show the actual product
  with legible text and MUST be preferred over a generic image whenever a concrete feature
  is mentioned. For a Product Update or feature-focused reel, USE a matching screenshot on
  every slide that names a specific feature (aim for at least 2 screenshot slides).
  Available screenshots (filename : feature): {_shots_catalog}
- focus: ONLY when a screenshot is used, where the reel should ZOOM IN to show what the
  narration is about. One of: top, center, bottom, left, right, topleft, topright,
  bottomleft, bottomright. (Dashboards keep key numbers/headers near the top; tables and
  lists fill the center.) Use "center" if unsure; "" when no screenshot.

Rules: be informative, rational, India-first. ONLY use facts from these proof points
or the cited source — no invented stats: {brand.get('proof_points', [])}.
Guardrails: {brand.get('guardrails', [])}.
Return JSON {{"slides": [...]}} with exactly {n_slides} slides."""

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.OPENAI_TEXT_MODEL,
        max_tokens=2000,
        messages=[
            {"role": "system", "content": build_system_prompt(brand)},
            {"role": "user", "content": prompt},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "reel", "schema": REEL_SCRIPT_SCHEMA, "strict": True},
        },
    )
    slides = json.loads(resp.choices[0].message.content)["slides"]
    log.info("Generated reel script: %d slides", len(slides))
    return slides


def format_caption(content: dict) -> str:
    """Assemble the final published caption: body + CTA + hashtags."""
    tags = " ".join(
        f"#{t.lstrip('#').strip()}" for t in content.get("hashtags", []) if t.strip()
    )
    parts = [content["caption"].strip(), content["cta"].strip(), tags]
    return "\n\n".join(p for p in parts if p)
