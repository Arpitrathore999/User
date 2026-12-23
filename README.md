# ELARA USERBOT

## Run locally (Python 3.11+)
1. Get API_ID and API_HASH at https://my.telegram.org, and BOT_TOKEN from @BotFather.
2. Create a MongoDB Atlas cluster and copy its connection string.
3. `pip install -r requirements.txt`
4. `cp .env.example .env`, fill it in, then `set -a; . ./.env; set +a` (quote values containing `&`).
5. `python main.py`, then send /start to your bot.

## Railway
Deploy the folder (Dockerfile is used), add the variables from `.env.example`, allow Railway
in Atlas Network Access, set the health check path to `/health`. Run one replica only.

## Login and string sessions
- Generate the key once: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- Set `DASHBOARD_URL` to your public https URL, then use /session in the bot. Web page is at `/`.
- Use HTTPS only in production. Locally, open http://localhost:8000 and leave DASHBOARD_URL empty.
- String sessions go to the user's Saved Messages. Userbot sessions are stored encrypted.

## Status
- Implemented: bot commands, phone OTP + 2FA, Telethon/Pyrogram string sessions, userbot (.help .ping .alive .id .logout), Shayari, AFK, auto-reply, auto-react, restart restore.
- Not implemented: QR login, full dashboard with user accounts, AI, auto read/typing, keyword monitor, message and chat tools, fun commands.
- Pyrogram 2.0.106 is no longer maintained upstream.

## Tests
`python -m unittest discover -s tests -t .`
