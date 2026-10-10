"""InZOB Social — review & approval dashboard.

    streamlit run dashboard.py

Pages: Review & Approve (see image + caption, edit, approve & post) · Calendar
(15-day plan, generate drafts, refresh strategy) · Strategy (the plan + sources).
Nothing posts to Facebook/Instagram until you click Approve & Post.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import streamlit as st

from config import config
from modules import analytics, assets_lib, drafts, pipeline, research, strategist

config.configure_logging()  # so reel/Sora warnings land in logs/run.log

st.set_page_config(page_title="InZOB Social", page_icon="📣", layout="wide")


@st.cache_data
def _brand() -> dict:
    return config.load_brand()


def _load_calendar() -> dict | None:
    if config.CALENDAR_FILE.exists():
        return json.loads(config.CALENDAR_FILE.read_text(encoding="utf-8"))
    return None


# ---------------------------------------------------------------- Review page
def page_review() -> None:
    st.header("✅ Review & Approve")
    pending = [d for d in drafts.list_drafts() if d.get("status") in ("draft", "approved")]
    st.caption(f"{len(pending)} post(s) awaiting your approval. Nothing is public until you post it.")

    if not pending:
        st.info("No drafts yet. Go to **📅 Calendar** and generate some, or run the daily job.")
        return

    fmt_keys = list(pipeline.FORMATS.keys())
    fmt_labels = list(pipeline.FORMATS.values())

    for d in pending:
        with st.container(border=True):
            col_img, col_txt = st.columns([1, 2])
            with col_img:
                if d.get("is_reel") and d.get("reel_path") and Path(d["reel_path"]).exists():
                    st.video(d["reel_path"])
                    st.caption(f"🎬 {pipeline.FORMATS.get(d.get('format'), 'Reel')}")
                    # Warn when the AI-video hook silently fell back to an image.
                    if d.get("ai_video_wanted") and d.get("ai_video_rendered", 0) < d["ai_video_wanted"]:
                        st.warning(
                            f"⚠️ AI video didn't render — shipped image slide(s) instead. "
                            f"Reason: {d.get('ai_video_error') or 'Sora unavailable'}. "
                            "Click 🔄 Generate to retry.")
                elif d.get("image_path") and Path(d["image_path"]).exists():
                    st.image(d["image_path"], use_container_width=True)
                    st.caption("🖼 Image")
                else:
                    st.warning("Not generated yet — pick a format and click Generate.")
            with col_txt:
                src = f" · source: [{d['source_name']}]({d['source_url']})" if d.get("source_url") else ""
                rec = d.get("slot", {}).get("format")
                rec_txt = f" · recommended: **{pipeline.FORMATS.get(rec, '?')}**" if rec else ""
                st.markdown(f"**{d['date']} · {d['theme']} · {d['audience']}**{src}{rec_txt}")
                edited = st.text_area("Caption", d["caption"], height=180, key=f"cap_{d['id']}")

                # Format chooser + (re)generate in that format.
                cur = d.get("format", "image")
                idx = fmt_keys.index(cur) if cur in fmt_keys else 0
                fcol1, fcol2 = st.columns([2, 1])
                sel_label = fcol1.selectbox(
                    "Format", fmt_labels, index=idx, key=f"fmt_{d['id']}",
                    help="Image = static · Image Reel = narrated slides · "
                         "Image + AI Video = Sora hook + slides · AI Video = all Sora (costly)")
                sel_key = fmt_keys[fmt_labels.index(sel_label)]
                if fcol2.button("🔄 Generate", key=f"gen_{d['id']}"):
                    with st.spinner(f"Generating {sel_label}... (AI video can take a few minutes)"):
                        d["caption"] = edited
                        pipeline.generate_in_format(_brand(), d["slot"], sel_key)
                    st.rerun()

                targets = "✅ Facebook   ✅ Instagram"
                if config.linkedin_enabled():
                    targets += "   ✅ LinkedIn"
                st.caption("Will post to:  " + targets)

                c1, c2, c3 = st.columns(3)
                if c1.button("✅ Approve & Post", key=f"post_{d['id']}", type="primary"):
                    d["caption"] = edited
                    with st.spinner("Publishing..."):
                        res = pipeline.publish_draft(d)
                    st.success(f"Posted! {res['platforms']}")
                    st.rerun()
                if c2.button("💾 Save edit", key=f"save_{d['id']}"):
                    d["caption"] = edited
                    drafts.save(d)
                    st.toast("Caption saved.")
                if c3.button("🗑 Discard", key=f"disc_{d['id']}"):
                    d["status"] = "discarded"
                    drafts.save(d)
                    st.rerun()


# -------------------------------------------------------------- Calendar page
def page_calendar() -> None:
    st.header("📅 Calendar")
    cal = _load_calendar()

    top = st.columns([3, 1])
    with top[0]:
        if cal:
            st.caption(f"Cycle {cal['cycle_start']} → {cal['cycle_end']} · "
                       f"{len(cal['slots'])} posts · trends from {cal.get('trends_used','?')}")
            if cal.get("new_features"):
                st.info("🆕 New inzob.com features: " + ", ".join(cal["new_features"]))
        else:
            st.warning("No calendar yet — refresh the strategy to build one.")
    with top[1]:
        if st.button("🔄 Refresh strategy", help="Web-search trends + crawl inzob.com, rebuild calendar"):
            with st.spinner("Researching trends + inzob.com, planning calendar..."):
                brand = _brand()
                trends = research.gather_trends(brand)
                site = research.crawl_site(brand)
                strategist.build_calendar(brand, trends, site, start=date.today())
            st.success("Strategy refreshed.")
            st.rerun()

    if not cal:
        return

    for s in cal["slots"]:
        did = drafts.draft_id(s["date"], s["theme"])
        existing = drafts.load(did)
        status = existing["status"] if existing else "not generated"
        with st.container(border=True):
            c1, c2 = st.columns([4, 1])
            with c1:
                fmt = s.get("format", "image")
                st.markdown(f"**{s['date']} · {s['theme']} · {s['audience']}** — "
                            f"_{status}_ · 🎯 {pipeline.FORMATS.get(fmt, fmt)}")
                st.write(s["angle"])
                if s.get("source_url"):
                    st.caption(f"source: [{s['source_name']}]({s['source_url']})")
            with c2:
                label = "Generate" if not existing else "Regenerate"
                if st.button(label, key=f"gen_{did}", help=f"Generates as {pipeline.FORMATS.get(s.get('format','image'))}"):
                    with st.spinner(f"Generating {pipeline.FORMATS.get(s.get('format','image'))}..."):
                        pipeline.generate_in_format(_brand(), s, s.get("format", "image"))
                    st.rerun()


# -------------------------------------------------------------- Strategy page
def page_strategy() -> None:
    st.header("📈 Strategy")
    if config.STRATEGY_FILE.exists():
        st.markdown(config.STRATEGY_FILE.read_text(encoding="utf-8"))
    else:
        st.info("No strategy yet. Go to **📅 Calendar** and click *Refresh strategy*.")


# ------------------------------------------------------------- Analytics page
def page_analytics() -> None:
    st.header("📊 Analytics")
    st.caption("Real reach + engagement from Facebook & Instagram. New pages start "
               "at zero — numbers grow over hours/days as posts get seen.")
    rows = analytics.collect_all()
    if not rows:
        st.info("No published posts yet. Approve & Post one, then come back.")
        return

    tot_reach = sum(r["reach"] for r in rows)
    tot_eng = sum(r["engagement"] for r in rows)
    c1, c2, c3 = st.columns(3)
    c1.metric("Published posts", len(rows))
    c2.metric("Total reach", tot_reach)
    c3.metric("Total engagement", tot_eng)

    if st.button("🔄 Refresh metrics"):
        st.rerun()

    st.dataframe(
        [{
            "Date": r["date"], "Theme": r["theme"], "Audience": r["audience"],
            "Reach": r["reach"], "Engagement": r["engagement"],
            "FB likes": r["fb"].get("likes", 0), "IG likes": r["ig"].get("likes", 0),
        } for r in rows],
        use_container_width=True, hide_index=True,
    )
    st.subheader("What's working")
    st.text(analytics.performance_brief())


# -------------------------------------------------------------- Assets page
def page_assets() -> None:
    st.header("📁 Product Assets")
    st.caption("Real InZOB screenshots + demo footage. The reel engine automatically "
               "uses a matching screenshot for feature/Product-Update slides (real UI "
               "beats AI images). From: " + str(config.DEMO_ASSETS_DIR))
    shots = assets_lib.screenshots()
    vids = assets_lib.videos()

    st.subheader(f"Feature screenshots ({len(shots)})")
    if not shots:
        st.warning("No screenshots found. Check DEMO_ASSETS_DIR in .env.")
    else:
        cols = st.columns(3)
        for i, s in enumerate(shots):
            with cols[i % 3]:
                st.image(str(s["path"]), caption=f"{s['label']}  ·  {s['file']}",
                         use_container_width=True)

    st.subheader(f"Demo videos ({len(vids)})")
    for v in vids:
        st.markdown(f"**{v['label']}** · `{v['file']}`")
        try:
            st.video(str(v["path"]))
        except Exception:  # noqa: BLE001
            st.caption("(preview unavailable for this format)")


PAGES = {
    "✅ Review & Approve": page_review,
    "📅 Calendar": page_calendar,
    "📊 Analytics": page_analytics,
    "📁 Assets": page_assets,
    "📈 Strategy": page_strategy,
}

st.sidebar.title("📣 InZOB Social")
st.sidebar.caption(_brand().get("tagline", ""))
choice = st.sidebar.radio("Go to", list(PAGES.keys()))
posted = len(drafts.list_drafts(status="posted"))
st.sidebar.metric("Posts published", posted)
PAGES[choice]()
