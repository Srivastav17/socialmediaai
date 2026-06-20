"""Prompt templates for the content planner (Claude)."""
from __future__ import annotations

from datetime import date

SYSTEM_PROMPT = (
    "You are an expert social media manager and copywriter for consumer brands. "
    "You write scroll-stopping, on-brand posts that feel human, never generic or "
    "'AI-slop'. You respect the brand's voice exactly and never invent product "
    "claims that aren't supported by the product list. Output is consumed by an "
    "automated pipeline, so follow the requested structure precisely."
)


def build_user_prompt(brand: dict, today: date) -> str:
    """Assemble the per-day user prompt from the brand profile."""
    products = ", ".join(brand.get("products", [])) or "the brand's products"
    return f"""Create ONE social media post for today.

Brand details
- Name: {brand.get('brand_name', 'the brand')}
- Tone of voice: {brand.get('tone', 'friendly and authentic')}
- Audience: {brand.get('audience', 'general consumers')}
- Primary color: {brand.get('primary_color', 'N/A')}
- Products: {products}

Today's date: {today.isoformat()}

Generate, as structured JSON:
- topic: a short, specific angle for today's post (vary it day to day; avoid repeating obvious themes)
- caption: 2-4 sentences, in the brand voice, written to stop the scroll. No hashtags inside the caption.
- cta: one short call to action
- hashtags: exactly 20 relevant hashtags, each WITHOUT the leading '#'
- image_prompt: a vivid, detailed prompt for an AI image generator that matches the topic and brand mood. Describe subject, styling, lighting, and composition. Do not include any text or logos in the image.
"""
