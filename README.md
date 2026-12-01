# 3aldjia (`@RabbatElBaytBot`) — New Era Telegram Moderation Bot

Production-ready Telegram moderation bot built with `python-telegram-bot` (webhooks), `FastAPI`, and `Uvicorn`, designed for deployment on a **Render Free Web Service** kept awake with **UptimeRobot**.

## Features

- **`/start` command**: Replies with `3aldjia`'s official Arabic HTML welcome message.
- **Medspark link moderation (groups & supergroups)**:
  - Automatically detects and deletes messages/captions (including embedded hyperlinks) containing `t.me/medsparkouargula` or `medspark.online` links.
  - Exempts group owners, administrators, anonymous admins, and linked-channel automatic forwards.
  - Tracks per-chat warnings in memory (`1/3`, `2/3`) and bans repeat offenders on the **3rd strike** (`3/3`), resetting their counter afterward.
- **Health endpoint**: `GET` and `HEAD` on `/health` (and `/`) return `{"status": "ok", "bot": "3aldjia"}` for Render and UptimeRobot.

## Deploy on Render (Free Web Service)

1. Push this repository to GitHub/GitLab.
2. In the [Render Dashboard](https://dashboard.render.com/), click **New + -> Web Service** and connect the repository.
3. Configure the service settings:
   - **Runtime**: `Python 3`
   - **Instance Type**: `Free`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     uvicorn main:app --host 0.0.0.0 --port $PORT
     ```
   - **Health Check Path**: `/health`
4. Add the following **Environment Variables** in Render (see `.env.example`):

   | Variable | Required | Description |
   | --- | --- | --- |
   | `BOT_TOKEN` | Yes | Bot token issued by `@BotFather` for `@RabbatElBaytBot` |
   | `WEBHOOK_URL` | Yes | Your Render service URL, e.g. `https://your-service-name.onrender.com` (no trailing slash) |
   | `WEBHOOK_SECRET` | Recommended | Random URL-safe secret segment used for `/webhook/<WEBHOOK_SECRET>` (defaults to `3aldjia_secret_path`) |
   | `PYTHON_VERSION` | Optional | Recommended: `3.12.8` for prebuilt wheels with the pinned dependencies |

5. Deploy the service. On startup, the bot automatically registers its Telegram webhook at `<WEBHOOK_URL>/webhook/<WEBHOOK_SECRET>`.

## Keep Awake with UptimeRobot

Render Free Web Services spin down after 15 minutes of inactivity. To keep the bot responsive:

1. Create a free account at [UptimeRobot](https://uptimerobot.com/).
2. Click **Add New Monitor**:
   - **Monitor Type**: `HTTP(s)`
   - **Friendly Name**: `3aldjia Bot`
   - **URL**: `https://<your-service-name>.onrender.com/health`
   - **Monitoring Interval**: `5 minutes`
3. Save the monitor. `/health` accepts both `GET` and `HEAD` requests and responds with HTTP `200 OK`.

## Required Telegram Group Admin Permissions

1. Add `@RabbatElBaytBot` to your Telegram group or supergroup.
2. Promote the bot to **Administrator** with at least these permissions enabled:
   - **Delete messages** — required to remove messages containing blocked Medspark links.
   - **Ban users** — required to ban members upon reaching `3/3` warnings.
3. Ensure the bot is allowed to **Send messages** in the group (and in forum topics, if enabled) so it can post warning and ban notices.

> **Note:** Warning counts are stored in memory (`warnings_store`) and reset whenever the service restarts or redeploys. Promoting the bot to Administrator also allows it to read all group messages regardless of BotFather's Group Privacy setting.

## Local Development

```bash
python -m venv venv
source venv/bin/activate  # On Windows PowerShell: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set `BOT_TOKEN`, `WEBHOOK_URL` (an HTTPS tunnel such as ngrok or Cloudflare Tunnel), and `WEBHOOK_SECRET`, then run:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
