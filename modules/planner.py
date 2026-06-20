"""Module 1 - Content Planner.

Generates the post (topic, caption, CTA, hashtags, image prompt) with Claude,
using structured outputs so the result is always valid JSON of the right shape.
Retries once on failure, per the spec.
"""
from __future__ import annotations

import json
import logging
from datetime import date

import anthropic

from config import config
from config.prompts import SYSTEM_PROMPT, build_user_prompt

log = logging.getLogger("smai.planner")

# Structured-output schema. Every object needs additionalProperties:false + required.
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


def _generate_once(brand: dict, today: date) -> dict:
    client = anthropic.Anthropic(api_key=config.CLAUDE_API_KEY)
    resp = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_prompt(brand, today)}],
        output_config={"format": {"type": "json_schema", "schema": POST_SCHEMA}},
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("Claude declined the request (stop_reason=refusal)")

    text = "".join(b.text for b in resp.content if b.type == "text")
    data = json.loads(text)
    log.info("Generated content. Topic: %s", data.get("topic"))
    return data


def generate_content(brand: dict, today: date) -> dict:
    """Generate one post's content. Retries once before giving up."""
    try:
        return _generate_once(brand, today)
    except Exception as e:  # noqa: BLE001 - retry on any failure per spec
        log.warning("Content generation failed (%s); retrying once.", e)
        return _generate_once(brand, today)


def format_caption(content: dict) -> str:
    """Assemble the final published caption: body + CTA + hashtags."""
    tags = " ".join(
        f"#{t.lstrip('#').strip()}" for t in content.get("hashtags", []) if t.strip()
    )
    parts = [content["caption"].strip(), content["cta"].strip(), tags]
    return "\n\n".join(p for p in parts if p)
