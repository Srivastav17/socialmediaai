# AI Social Media Engine

> **Research-driven content engine with a human approval gate, built for a healthtech startup (InZob).**

## The problem

A small team can't post consistently, and AI tools that post on their own produce generic content and brand risk.

## The product call

AI does the research, planning and drafting; **a person approves every post**. The engine researches trends and the company's own site, builds a themed 15-day calendar, drafts caption and image daily, and nothing goes live until it is approved in a dashboard.

Built solo: content strategy, prompts, pipeline, dashboard and publishing integrations.

---

## Technical README


A research-driven content engine for branded social posts (caption + AI image) on
Facebook and Instagram, with a **review-and-approve dashboard** — nothing goes live
without your click. Built for InZOB.

```
Refresh strategy (every ~15 days)
  web-search trends + crawl inzob.com -> 15-day calendar (4 themes, 3 posts/week)

Daily
  pick today's calendar slot -> generate caption + image -> save as DRAFT

Dashboard (Strategy -> Calendar -> Post copy -> View -> Approve -> Post)
  you review the image + caption -> Approve & Post -> FB + IG + log to Sheet
```

**Themes:** Information · Research · Quiz · Product Update (weekly).
**Config:** OpenAI for text + images (+ live web search) · Facebook + Instagram ·
Google Sheet (log) · Google Drive (image hosting via your OAuth).

## Documentation
- **[SETUP.md](SETUP.md)** — step-by-step credential checklist (do this first).
- **[docs/INZOB_BRAND.md](docs/INZOB_BRAND.md)** — InZOB brand & content source
  (voice, audiences, content pillars, proof points, guardrails).
- **[docs/CONVERSATION_LOG.md](docs/CONVERSATION_LOG.md)** — decisions, rationale,
  and the full setup walkthrough from the planning chat.

## The content engine — how to run it

```bash
# 1. Plan: research the web + inzob.com, build the 15-day calendar (every ~15 days)
.venv\Scripts\python.exe scripts\refresh_strategy.py

# 2. Daily: turn today's calendar slot into a Draft (caption + image). No posting.
.venv\Scripts\python.exe main.py

# 3. Review & approve in the dashboard — this is where posts go live
.venv\Scripts\streamlit run dashboard.py
```

In the dashboard: **📈 Strategy** (the plan + sources) → **📅 Calendar** (generate
drafts, refresh strategy) → **✅ Review & Approve** (see image + caption, edit,
**Approve & Post** to FB + IG). `scripts/publish_approved.py` is a CLI alternative
to the Approve button for scheduled publishing.

## Project layout

```
social-media-ai/
  config/      config.py (settings/paths), prompts.py (post + slot prompts)
  modules/     research.py    (web-search trends + inzob.com crawl)
               strategist.py  (build the themed 15-day calendar)
               planner.py     (caption from a calendar slot)
               image_generator.py, drafts.py (draft store), pipeline.py
               sheets.py (Sheet + Drive), publisher.py (FB + IG)
  strategy/    calendar.json, strategy.md     (generated plan; gitignored)
  knowledge/   trends.json, inzob_site.json   (research snapshots; gitignored)
  drafts/      <date>-<theme>.json            (pending posts; gitignored)
  output/      images/                        (generated PNGs)
  scripts/     refresh_strategy.py, publish_approved.py, doctor.py, preview.py
  dashboard.py Streamlit review/approve UI
  main.py      daily: generate today's draft (no posting)
  brand.json   brand profile (voice, audiences, pillars, proof points, guardrails)
```

## Setup

1. **Python 3.12+**, then install deps:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```

2. **Configure** — copy `.env.example` to `.env` and fill in the values:
   - `OPENAI_API_KEY` — from the OpenAI dashboard (powers both text and images).
   - `META_PAGE_ACCESS_TOKEN`, `FACEBOOK_PAGE_ID`, `INSTAGRAM_ACCOUNT_ID` — see Meta below.
   - `GOOGLE_SHEET_ID`, `GOOGLE_DRIVE_FOLDER_ID` — see Google below.

3. **Edit `brand.json`** — your brand name, tone, products, audience.

### Google (Sheets + Drive)
- In Google Cloud, create a **service account** and download its JSON key as
  `service_account.json` in this folder (path configurable via
  `GOOGLE_SERVICE_ACCOUNT_FILE`).
- Enable the **Google Sheets API** and **Google Drive API**.
- Create a Google Sheet, put its ID in `GOOGLE_SHEET_ID`, and **share the sheet
  with the service account's `client_email`** (Editor).
- Create a Drive folder for images, put its ID in `GOOGLE_DRIVE_FOLDER_ID`, and
  share it with the same `client_email`.

### Meta (Facebook + Instagram)
- You need a **Facebook Page** and an **Instagram Business/Creator account**
  linked to it.
- Create a Meta app and generate a **long-lived Page access token** with:
  `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`,
  `instagram_content_publish`.
- Instagram publishing requires a **publicly reachable image URL** — this app
  hosts the image on Drive and passes that URL to Instagram automatically.

## Run it once

```bash
python main.py
```

You should see a new row in the Sheet, a PNG in `output/images/`, and (with
valid Meta tokens) live posts on both platforms. Logs go to `logs/run.log`.

## Schedule it (daily, ~9:00 AM)

**Windows Task Scheduler**
```
Program/script:  C:\Users\Tejas\social-media-ai\.venv\Scripts\python.exe
Arguments:       C:\Users\Tejas\social-media-ai\main.py
Start in:        C:\Users\Tejas\social-media-ai
Trigger:         Daily at 09:00
```

**Linux/macOS cron**
```
0 9 * * *  cd /path/to/social-media-ai && /path/to/.venv/bin/python main.py
```

## Error handling
- Content generation and image generation each **retry once**.
- If a platform fails to publish, the run continues and the Sheet row is marked
  `Failed` (the other platform still posts).

## Where to deploy
See the deployment notes — this can run on your PC via Task Scheduler, or
unattended on a small always-on host (a $5–6/mo cloud VM, or a serverless
scheduled job). For a brand that must post even when your laptop is off, a small
always-on VM with cron is the simplest reliable option.
