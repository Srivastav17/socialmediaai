# Project conversation log

A record of the chat that produced this project — decisions, rationale, and all
the setup guidance — so nothing is lost between sessions. Written 2026-06-20.

> **Update 2026-06-20:** Text generation switched from Claude to **OpenAI** —
> OpenAI now powers *both* text and images, so `CLAUDE_API_KEY` is no longer
> needed. The mentions of Claude below are kept for historical context; the
> active setup is **7 values** in `.env` (no Claude key). See `SETUP.md`.

---

## What we're building
An MVP that, once a day, automatically:
1. generates a branded post (topic, caption, CTA, 20 hashtags) with **Claude**,
2. generates a matching image with **OpenAI**,
3. logs the post to a **Google Sheet**,
4. hosts the image on **Google Drive** (so Instagram can read it),
5. publishes to **Facebook** and **Instagram**,
6. writes a run log.

It runs unattended on a daily schedule. Source of truth for scope: `README.md`
and the original PRD.

---

## Key decisions made

### Build it as a SEPARATE project (not inside the inzob CRM)
- Zero code/dependency/runtime overlap with the Node.js healthcare CRM.
- Its own git repo at `C:\Users\Tejas\social-media-ai`, its own `.env`, its own
  deploy lifecycle and secrets.
- Reason it matters long-term: this will grow into a product sold to inzob
  customers, so it should stay independently shippable.
- Work on it in a **separate VS Code window** (Open Folder → the project), so the
  Python interpreter, venv, terminal, and git panel all key off the right folder.

### Feature choices (confirmed by the user)
- **Images:** AI-generated daily via **OpenAI** (`gpt-image-1`). Requires an
  OpenAI API key + billing.
- **Platforms:** **Facebook + Instagram.** Because Instagram's API needs a
  publicly reachable image URL, we host the image on Google Drive.
- **Storage:** **Google Sheet** (not a local file). Since Instagram needs Drive
  anyway, the Google service account is required regardless, so the Sheet is the
  natural choice.

### Things clarified along the way
- **Claude API key is NOT on claude.ai.** That's the chat subscription. The API
  key lives at **console.anthropic.com** (separate product, pay-as-you-go billing).
- **Claude can't make images** — it's text only. That's why an image provider
  (OpenAI) is needed in addition to Claude.
- **"Share the Sheet with you" is a misconception.** The app logs in as a Google
  **service account** (a robot account). You share the Sheet and Drive folder
  with the robot's `client_email`, found inside `service_account.json` — not with
  Claude, and not with a person.
- **The existing inzob WhatsApp/Meta integration is untouched.** This uses a
  brand-new, separate Meta app with different permissions
  (`pages_manage_posts`, `instagram_content_publish`). Zero overlap with WhatsApp.

---

## Secrets needed (full set for the chosen config)

8 values in `.env` + 1 file. Full step-by-step is in `SETUP.md`.

| Secret | Source |
|---|---|
| `CLAUDE_API_KEY` | console.anthropic.com → Settings → API Keys |
| `OPENAI_API_KEY` | platform.openai.com → API keys |
| `META_PAGE_ACCESS_TOKEN` | New Meta app → Graph API Explorer → long-lived Page token |
| `FACEBOOK_PAGE_ID` | Graph Explorer: `GET /me/accounts` |
| `INSTAGRAM_ACCOUNT_ID` | Graph Explorer: `GET /{page-id}?fields=instagram_business_account` |
| `GOOGLE_SHEET_ID` | Sheet URL; share Sheet with the service-account email |
| `GOOGLE_DRIVE_FOLDER_ID` | Drive folder URL; share folder with the service-account email |
| `service_account.json` (file) | Google Cloud → service account → JSON key |

The brand's Facebook Page already exists: `facebook.com/profile.php?id=61590548981695`
(the trailing number is the likely `FACEBOOK_PAGE_ID` — confirm via `GET /me/accounts`).

---

## Meta setup (from "I have a Page" onward)
1. Link an **Instagram Business/Creator** account to the Page (Meta Business Suite
   → Page → Settings → Linked accounts → Instagram).
2. Create a **new** Business app at developers.facebook.com; add Facebook Login +
   Instagram products.
3. Graph API Explorer → select the Page → grant
   `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`,
   `instagram_content_publish` → generate token → **exchange for a long-lived
   token**.
4. Confirm IDs with `GET /me/accounts` and
   `GET /{page-id}?fields=instagram_business_account`.

## Google setup
1. console.cloud.google.com → project → enable **Sheets API** + **Drive API**.
2. Create a **service account** → **Keys → Add key → JSON** → save as
   `service_account.json` in the project folder (secret; gitignored).
3. Copy `client_email` from that JSON.
4. Create a Sheet → **share with `client_email` (Editor)** → copy `GOOGLE_SHEET_ID`.
5. Create a Drive folder → **share with `client_email` (Editor)** → copy
   `GOOGLE_DRIVE_FOLDER_ID`.

---

## Deployment options
- **Your PC + Windows Task Scheduler** (`run.bat`) — free; only fires when the PC
  is on.
- **Small always-on cloud VM + cron** (~$5–6/mo, e.g. Lightsail) — recommended for
  reliable daily posting; matches how inzob is already hosted.
- **GitHub Actions scheduled workflow** (`.github/workflows/daily.yml`, 09:00 IST)
  — free, no server to manage; put the 8 secrets in repo Settings → Secrets, and
  the full key file as `GOOGLE_SERVICE_ACCOUNT_JSON`.

---

## Status at end of this session
- Full MVP code written, compiles, dependencies installed in `.venv`, all modules
  import cleanly.
- `scripts/doctor.py` validates setup without posting; currently reports the
  missing credentials (expected until `.env` is filled).
- Committed to git. Remaining work is **external account setup only** — no more
  code required for the MVP.

## Open / future enhancements
- Auto-refresh the Meta long-lived token (~60-day expiry).
- Optional logo compositing onto the AI image (`brand.json` already references
  `assets/logo.png`; MVP doesn't overlay it yet).
- V2 items from the PRD (festival awareness, multiple posts/day, approval
  workflow, multi-brand, etc.).
