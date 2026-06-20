# AI Social Media Automation (MVP)

Generates and publishes one branded social media post per day — caption + AI
image — to Facebook and Instagram, and logs everything to Google Sheets.

```
Generate content (Claude) -> Generate image (OpenAI) -> Save to Sheets
        -> Host image on Drive -> Publish to FB + IG -> Log result
```

**Confirmed config:** AI images (OpenAI) · Facebook + Instagram · Google Sheet.

## Documentation
- **[SETUP.md](SETUP.md)** — step-by-step credential checklist (do this first).
- **[docs/CONVERSATION_LOG.md](docs/CONVERSATION_LOG.md)** — decisions, rationale,
  and the full setup walkthrough from the planning chat.

## Project layout

```
social-media-ai/
  config/      config.py (settings/paths/logging), prompts.py (Claude prompt)
  modules/     planner.py, image_generator.py, sheets.py, publisher.py
  assets/      logo.png, products/      (brand assets — you add these)
  output/      images/                  (generated PNGs)
  logs/        run.log
  brand.json   brand profile
  main.py      run the daily pipeline once
```

## Setup

1. **Python 3.12+**, then install deps:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```

2. **Configure** — copy `.env.example` to `.env` and fill in the values:
   - `CLAUDE_API_KEY` — from the Anthropic Console.
   - `OPENAI_API_KEY` — from the OpenAI dashboard (used for images).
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
