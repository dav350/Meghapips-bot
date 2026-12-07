# MeghaPips Telegram Bot

Free signal onboarding and premium member access for MeghaPips. Built with aiogram 3.x and sqlite.

## What it does
- /start shows a menu with free signals, premium, how it works, and help.
- /free shows your Exness partner link from .env.
- /premium lets users request premium access. Admins approve by hand.
- Admins post with /free_signal and /premium_signal to channel IDs from .env.
- Admins use /broadcast, /stats, /approve, /reject, /givepremium, /revokepremium.

## Get a token
Open @BotFather in Telegram, send /newbot, follow the steps, copy the token.

## Run locally
1. python -m venv .venv
2. Activate it: source .venv/bin/activate
3. pip install -r requirements.txt
4. Copy .env.example to .env: cp .env.example .env
5. Open .env and paste BOT_TOKEN, ADMIN_IDS, EXNESS_PARTNER_LINK, FREE_CHANNEL_ID, PREMIUM_CHANNEL_ID, WHATSAPP_LINK.
6. python main.py

Channel IDs: add the bot as admin to each channel, post in the channel, use a tool like @userinfobot to get the -100... ID, or check updates with the bot. Put the ID in .env.

## Railway
New project from the GitHub repo, add BOT_TOKEN and the other .env values, confirm the Procfile worker starts. Check current free-credit terms before deploying.

## Render
Create a Background Worker, start command python main.py, add BOT_TOKEN and the other .env values. Background workers may not be free, and free web services sleep, which stops polling.

## Setup still needed
Your bot token, your real Exness partner link, your free and premium channel IDs, and your WhatsApp link. Premium approval in this bot is manual only. The bot does not verify payment.
