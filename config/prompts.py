"""Prompt templates for the content planner (OpenAI).

Reads the brand profile (brand.json) and assembles the daily prompt. When the
brand provides richer fields - content_pillars, hooks, proof_points, guardrails -
they are woven in so posts stay on-brand and, for regulated brands, safe. A plain
brand profile (name/tone/audience/products only) still works.
"""
from __future__ import annotations

from datetime import date

SYSTEM_PROMPT = (
    "You are an expert social media manager and copywriter for consumer brands. "
    "You write scroll-stopping, on-brand posts that feel human, never generic or "
    "'AI-slop'. You respect the brand's voice exactly and never invent product "
    "claims that aren't supported by the brand profile. Output is consumed by an "
    "automated pipeline, so follow the requested structure precisely."
)


def build_system_prompt(brand: dict) -> str:
    """System prompt, extended with the brand's hard guardrails if it has any."""
    guardrails = brand.get("guardrails") or []
    if not guardrails:
        return SYSTEM_PROMPT
    rules = "\n".join(f"- {g}" for g in guardrails)
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"You are writing for {brand.get('brand_name', 'the brand')}, and you MUST "
        f"obey these non-negotiable rules. Breaking any one makes the post unusable:\n"
        f"{rules}"
    )


def _bullets(items: list) -> str:
    return "\n".join(f"  - {i}" for i in items)


def _audience_angle(brand: dict, name: str) -> str:
    for a in brand.get("audiences", []):
        if a.get("name") == name:
            return a.get("angle", "")
    return ""


# Per-theme guidance for slot-based generation.
_THEME_GUIDE = {
    "Information": "Teach the audience something genuinely useful and rational about "
                   "using AI in a clinic. Lead with the value, back it with a concrete point.",
    "Research": "Reference the cited news/study as EXTERNAL industry context and explain "
                "plainly what it means for Indian clinics. Attribute it (e.g. 'A recent "
                "<source> study...'). CRITICAL: any third-party tool/model named in the study "
                "is NOT an InZOB product — never imply it is ours and never tell readers to "
                "'explore' it. Bridge from the finding to a REAL InZOB capability/proof point "
                "(e.g. '...the same principle behind how InZOB grounds every suggestion in "
                "cited guidelines'). The CTA must point to InZOB, not the external tool.",
    "Quiz": "Open with an engaging question to drive comments. Then reveal the correct "
            "answer with a one-line why. The answer MUST match the provided quiz answer exactly.",
    "Product Update": "Spotlight the specific InZOB feature in the angle. Make the benefit "
                      "concrete for the audience. No invented capabilities.",
}


def _hashtag_instruction(brand: dict) -> str:
    """Prefer the researched tiered set (broad+niche+local+community) if present."""
    import json
    from config import config
    tiered = {}
    f = config.KNOWLEDGE_DIR / "hashtags.json"
    if f.exists():
        try:
            tiered = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            tiered = {}
    base = "hashtags: exactly 20 hashtags WITHOUT '#'"
    if any(tiered.get(k) for k in ("broad", "niche", "local", "community")):
        return (base + ". Build a discovery-optimised mix: ~5 broad, ~9 niche, "
                "~4 local/India, ~2 community. Choose from: "
                f"BROAD={tiered.get('broad', [])} NICHE={tiered.get('niche', [])} "
                f"LOCAL={tiered.get('local', [])} COMMUNITY={tiered.get('community', [])}")
    bank = brand.get("hashtag_bank") or []
    return base + (". Prefer this bank: " + ", ".join(bank) if bank else "")


def build_slot_user_prompt(brand: dict, slot: dict) -> str:
    """Assemble the per-post prompt from a calendar slot (theme-aware)."""
    theme = slot.get("theme", "Information")
    audience = slot.get("audience", brand.get("audience", "general"))

    sections = [
        f"Create ONE {theme} social media post for {brand.get('brand_name')}.",
        "",
        f"Tagline: {brand.get('tagline','')}",
        f"Tone: {brand.get('tone','')}",
        "",
        f"THEME: {theme} — {_THEME_GUIDE.get(theme, '')}",
        f"AUDIENCE (write to them only): {audience} — angle: {_audience_angle(brand, audience)}",
        f"VALUE TO LAND: {slot.get('value_angle','')}",
        "",
        f"The single point this post must make:\n  {slot.get('angle','')}",
    ]
    if slot.get("key_points"):
        sections += ["", "Talking points (use, don't invent beyond these):",
                     _bullets(slot["key_points"])]
    if slot.get("source_url"):
        sections += ["", f"Cite this source by name in the caption: "
                         f"{slot.get('source_name','source')} ({slot['source_url']})"]
    if theme == "Quiz":
        sections += ["", f"Quiz question: {slot.get('quiz_question','')}",
                     f"Correct answer (must appear in the post): {slot.get('quiz_answer','')}"]

    if slot.get("problem_stat"):
        sections += ["", "OPEN by validating the audience's real problem with this data "
                         f"point, THEN position InZOB as the answer: {slot['problem_stat']}",
                     "Do not invent any numbers beyond this and the proof points."]
    if slot.get("style") == "fomo":
        sections += ["", "Make this post create genuine FOMO: clinics adopting AI are "
                         "pulling ahead; frame an early-mover advantage and the cost of "
                         "waiting. Keep it credible and specific — never fake scarcity."]

    sections += [
        "",
        "You may ONLY state facts supported by the talking points, the cited source, or "
        "these brand proof points:",
        _bullets(brand.get("proof_points", [])),
        "",
        "Generate, as structured JSON:",
        "- topic: short internal label",
        "- caption: 2-4 sentences in brand voice, scroll-stopping. No hashtags inside.",
        "- cta: one short call to action",
        "- " + _hashtag_instruction(brand),
        "- image_prompt: a vivid, photographic prompt matching the topic and brand mood. "
        "Describe subject, styling, lighting, composition. Absolutely NO text, words, "
        "letters, numbers, signage, charts with labels, or logos in the image.",
    ]
    return "\n".join(sections)


def build_user_prompt(brand: dict, today: date) -> str:
    """Assemble the per-day user prompt from the brand profile."""
    products = ", ".join(brand.get("products", [])) or "the brand's products"

    # Rotate the focus pillar and audience deterministically by date so posts
    # don't repeat day to day, while staying reproducible for a given date.
    ordinal = today.toordinal()
    sections = [
        "Create ONE social media post for today.",
        "",
        "Brand details",
        f"- Name: {brand.get('brand_name', 'the brand')}",
        f"- Tagline: {brand.get('tagline', 'N/A')}",
        f"- Tone of voice: {brand.get('tone', 'friendly and authentic')}",
        f"- Primary color: {brand.get('primary_color', 'N/A')}",
        f"- Products: {products}",
    ]

    audiences = brand.get("audiences") or []
    if audiences:
        aud = audiences[ordinal % len(audiences)]
        sections += [
            "",
            "Write to THIS audience today (use their angle, speak to them only):",
            f"- {aud.get('name')}: {aud.get('angle')}",
        ]
    else:
        sections += ["", f"- Audience: {brand.get('audience', 'general consumers')}"]

    pillars = brand.get("content_pillars") or []
    if pillars:
        pillar = pillars[ordinal % len(pillars)]
        sections += [
            "",
            f"Today's content pillar (build the post around ONE specific point from it): "
            f"{pillar.get('name')}",
            _bullets(pillar.get("points", [])),
        ]

    hooks = brand.get("hooks") or []
    if hooks:
        hook = hooks[ordinal % len(hooks)]
        sections += [
            "",
            "Suggested hook to open with (adapt it; don't repeat it verbatim every day):",
            f"  {hook}",
        ]

    proof = brand.get("proof_points") or []
    if proof:
        sections += [
            "",
            "You may ONLY cite these facts/numbers. Do not invent any others:",
            _bullets(proof),
        ]

    hashtag_bank = brand.get("hashtag_bank") or []
    hashtag_rule = (
        "hashtags: exactly 20 relevant hashtags, each WITHOUT the leading '#'"
    )
    if hashtag_bank:
        hashtag_rule += (
            ". Prefer this bank, mixing broad + niche tags: "
            + ", ".join(hashtag_bank)
        )

    sections += [
        "",
        f"Today's date: {today.isoformat()}",
        "",
        "Generate, as structured JSON:",
        "- topic: a short, specific angle for today's post tied to the pillar above (vary it day to day)",
        "- caption: 2-4 sentences, in the brand voice, written to stop the scroll. No hashtags inside the caption.",
        "- cta: one short call to action",
        f"- {hashtag_rule}",
        "- image_prompt: a vivid, detailed prompt for an AI image generator that matches the topic and brand mood. "
        "Describe subject, styling, lighting, and composition. Do not include any text or logos in the image.",
    ]
    return "\n".join(sections)
