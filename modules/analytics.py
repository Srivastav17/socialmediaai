"""Analytics — pull real reach/engagement for posted content from the Graph API.

Feeds two things:
  * the dashboard's Analytics page (see what's working), and
  * the strategist (a compact 'what performed best' brief, so future calendars
    lean into the themes/angles that actually land).

New pages have little data, so every metric is fetched defensively — missing
metrics resolve to 0 rather than erroring.
"""
from __future__ import annotations

import logging

import requests

from config import config
from modules import drafts

log = logging.getLogger("smai.analytics")

GRAPH = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"


def _get(path: str, params: dict) -> dict:
    params = {**params, "access_token": config.META_PAGE_ACCESS_TOKEN}
    try:
        r = requests.get(f"{GRAPH}/{path}", params=params, timeout=30)
        return r.json()
    except Exception as e:  # noqa: BLE001
        return {"error": {"message": str(e)}}


def _facebook_metrics(post_id: str) -> dict:
    out = {"likes": 0, "comments": 0, "shares": 0, "impressions": 0, "reach": 0}
    j = _get(post_id, {"fields": "likes.summary(true),comments.summary(true),shares"})
    out["likes"] = j.get("likes", {}).get("summary", {}).get("total_count", 0)
    out["comments"] = j.get("comments", {}).get("summary", {}).get("total_count", 0)
    out["shares"] = j.get("shares", {}).get("count", 0)
    ins = _get(f"{post_id}/insights",
               {"metric": "post_impressions,post_impressions_unique"})
    for m in ins.get("data", []):
        vals = m.get("values", [{}])
        v = vals[0].get("value", 0) if vals else 0
        if m["name"] == "post_impressions":
            out["impressions"] = v
        elif m["name"] == "post_impressions_unique":
            out["reach"] = v
    return out


def _instagram_metrics(media_id: str) -> dict:
    out = {"likes": 0, "comments": 0, "reach": 0, "views": 0, "saved": 0}
    j = _get(media_id, {"fields": "like_count,comments_count"})
    out["likes"] = j.get("like_count", 0)
    out["comments"] = j.get("comments_count", 0)
    # Media insight metric names vary by API version; try the common set.
    ins = _get(f"{media_id}/insights", {"metric": "reach,saved,views"})
    if "error" in ins:  # older versions use 'impressions' instead of 'views'
        ins = _get(f"{media_id}/insights", {"metric": "reach,saved,impressions"})
    for m in ins.get("data", []):
        vals = m.get("values", [{}])
        v = vals[0].get("value", 0) if vals else 0
        key = "views" if m["name"] in ("views", "impressions") else m["name"]
        out[key] = v
    return out


def metrics_for(draft: dict) -> dict:
    """Return {facebook:{...}, instagram:{...}} for one posted draft."""
    plat = draft.get("platforms", {})
    res = {"facebook": None, "instagram": None}
    fb = plat.get("facebook")
    ig = plat.get("instagram")
    if fb and not str(fb).startswith(("FAILED", "SKIPPED")):
        res["facebook"] = _facebook_metrics(fb)
    if ig and not str(ig).startswith(("FAILED", "SKIPPED")):
        res["instagram"] = _instagram_metrics(ig)
    return res


def collect_all() -> list[dict]:
    """Metrics for every posted draft, newest first."""
    rows = []
    for d in drafts.list_drafts(status="posted"):
        m = metrics_for(d)
        fb, ig = m["facebook"] or {}, m["instagram"] or {}
        rows.append({
            "id": d["id"], "date": d["date"], "theme": d["theme"],
            "audience": d["audience"], "value_angle": d.get("value_angle", ""),
            "fb": fb, "ig": ig,
            "engagement": (fb.get("likes", 0) + fb.get("comments", 0) + fb.get("shares", 0)
                           + ig.get("likes", 0) + ig.get("comments", 0) + ig.get("saved", 0)),
            "reach": fb.get("reach", 0) + ig.get("reach", 0),
        })
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows


def performance_brief(top: int = 5) -> str:
    """A compact 'what worked' summary the strategist can read into its prompt."""
    rows = [r for r in collect_all() if r["engagement"] or r["reach"]]
    if not rows:
        return "No performance data yet (posts are new)."
    rows.sort(key=lambda r: (r["engagement"], r["reach"]), reverse=True)
    lines = ["Best-performing posts so far (engagement | reach):"]
    for r in rows[:top]:
        lines.append(f"- {r['theme']}/{r['audience']} ({r['value_angle']}): "
                     f"{r['engagement']} | {r['reach']}")
    return "\n".join(lines)
