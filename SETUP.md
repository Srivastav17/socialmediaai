# Setup checklist

Fill these in, then run `python scripts/doctor.py` to verify before going live.
Your chosen config: **AI images (OpenAI)** + **Facebook & Instagram** + **Google Sheet**.

You need **8 values** in `.env` plus **1 file** (`service_account.json`).

---

## A. Claude API key  → `CLAUDE_API_KEY`
- Go to **console.anthropic.com** (NOT claude.ai — that's the chat subscription, a
  different product with no API key).
- Sign in → **Settings → API Keys → Create Key**.
- Add a small amount of billing credit (the API is pay-as-you-go).
- Copy the key (shown once).

## B. OpenAI API key  → `OPENAI_API_KEY`  (for the daily image)
- Go to **platform.openai.com → API keys → Create new secret key**.
- Add billing/credit. Copy the key (shown once).

## C. Google service account  → `service_account.json` + 2 IDs
The app logs into Google as a "service account" (a robot account). You share your
Sheet and Drive folder **with the robot's email** — not with a person.

1. **console.cloud.google.com** → create/select a project.
2. **APIs & Services → Library** → enable **Google Sheets API** and **Google Drive API**.
3. **APIs & Services → Credentials → Create credentials → Service account** → create.
4. Open the service account → **Keys → Add key → JSON** → download.
   Rename the file to **`service_account.json`** and put it in this project folder.
5. Open that JSON file and copy the **`client_email`** value
   (e.g. `poster@my-project.iam.gserviceaccount.com`). You'll share things with it.

   → `GOOGLE_SHEET_ID`
   - Create a Google Sheet.
   - ID is in the URL: `docs.google.com/spreadsheets/d/`**`THIS_PART`**`/edit`
   - **Share the Sheet with the `client_email`** as **Editor**.

   → `GOOGLE_DRIVE_FOLDER_ID`  (hosts images so Instagram can read them)
   - Create a Drive folder.
   - ID is in the URL: `drive.google.com/drive/folders/`**`THIS_PART`**
   - **Share the folder with the same `client_email`** as **Editor**.

## D. Meta (Facebook + Instagram)  → 3 values
This is a **brand-new Meta app**. It does **NOT** touch your existing inzob WhatsApp
setup — different app, different permissions, zero overlap.

Prerequisites: a Facebook **Page** for this brand, and an Instagram
**Business/Creator** account **linked to that Page** (Instagram app → Settings →
linked Facebook Page).

1. **developers.facebook.com → Create App** (type: Business).
2. Add the **Facebook Login** and **Instagram** products.
3. Open **Tools → Graph API Explorer**, select your app, and generate a User token
   with these permissions:
   `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`, `instagram_content_publish`.
4. **Exchange it for a long-lived token** (short ones expire in ~1 hour) — use the
   **Access Token Tool** or the token-exchange endpoint. This long-lived **Page**
   token is your value.

   → `META_PAGE_ACCESS_TOKEN` = the long-lived Page token from step 4.
   → `FACEBOOK_PAGE_ID`       = Graph Explorer: `GET /me/accounts` (your Page's id).
   → `INSTAGRAM_ACCOUNT_ID`   = Graph Explorer:
        `GET /{page-id}?fields=instagram_business_account`

---

## Finish
1. Copy `.env.example` to `.env` and paste in all 8 values.
2. Put `service_account.json` in the project folder.
3. Edit `brand.json` (name, tone, products).
4. Verify (no posts made):
   ```
   .venv\Scripts\python.exe scripts\doctor.py
   ```
   Fix any `[FAIL]` lines.
5. First real post:
   ```
   .venv\Scripts\python.exe main.py
   ```

## Tokens that expire
- A "long-lived" Meta Page token lasts ~60 days. You'll need to refresh it
  periodically (a future enhancement can automate this).
- Claude / OpenAI / Google keys do not expire on a schedule.
