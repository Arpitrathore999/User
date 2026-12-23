import logging

from telethon import Button, TelegramClient, events
from telethon.sessions import StringSession

import messages

log = logging.getLogger("elara.bot")
COMMANDS = ("start", "help", "dashboard", "connect", "accounts", "status", "disconnect", "session")


def reply_for(command: str, dashboard_url: str, db_ok: bool) -> str:
    if command in ("session", "connect"):
        return (f"Log in securely here (never send your code in chat): {dashboard_url}"
                if dashboard_url else messages.NO_DASHBOARD)
    if command == "dashboard":
        return f"Your dashboard: {dashboard_url}" if dashboard_url else messages.NO_DASHBOARD
    if command == "status":
        return f"Bot: online\nDatabase: {'connected' if db_ok else 'unreachable'}"
    return {"start": messages.START, "help": messages.HELP, "accounts": messages.ACCOUNTS, "disconnect": messages.DISCONNECT}[command]


async def start_bot(cfg, db) -> TelegramClient:
    client = TelegramClient(StringSession(), cfg.api_id, cfg.api_hash,
                            flood_sleep_threshold=60)
    pattern = rf"(?i)^/({'|'.join(COMMANDS)})(?:@(\w+))?(?:\s|$)"
    await client.start(bot_token=cfg.bot_token)
    me = await client.get_me()

    @client.on(events.NewMessage(incoming=True, pattern=pattern))
    async def handle(event):
        command, target = event.pattern_match.group(1).lower(), event.pattern_match.group(2)
        if target and target.lower() != me.username.lower():
            return
        if not event.is_private:
            await event.reply("Please message me privately.")
            return
        db_ok = await db.ping() if command == "status" else True
        buttons = None
        if command in ("start", "dashboard", "session", "connect") and cfg.dashboard_url:
            buttons = [Button.url("Open Dashboard", cfg.dashboard_url)]
        await event.reply(reply_for(command, cfg.dashboard_url, db_ok),
                          buttons=buttons, link_preview=False)

    log.info("Management bot started as @%s", me.username)
    return client
