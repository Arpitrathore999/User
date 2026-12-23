"""Runs one isolated Telethon client per connected account. Sessions are stored encrypted."""
import logging
import time

from cryptography.fernet import Fernet
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji

from automations import command as run_command, incoming, new_state

log = logging.getLogger("elara.userbot")
HELP = """ELARA USERBOT
.help .ping .alive .id .logout
.shayari (reply) | off | list | pause | resume | random | add | cooldown
.afk [reason] | .back
.autoreply add word | reply | remove | list
.react ❤ | off
.stop  Stop all automations"""


class UserbotManager:
    def __init__(self, cfg, db):
        self.cfg, self.sessions, self.states = cfg, db.db.sessions, db.db.states
        self.fernet, self.clients = Fernet(cfg.encryption_key), {}

    async def add(self, user_id, session):
        await self._run(user_id, session)
        token = self.fernet.encrypt(session.encode()).decode()
        await self.sessions.update_one({"_id": user_id}, {"$set": {"session": token}}, upsert=True)

    async def restore(self):
        async for row in self.sessions.find():
            try:
                await self._run(row["_id"], self.fernet.decrypt(row["session"].encode()).decode())
            except Exception as exc:
                log.warning("Restore failed for one account: %s", type(exc).__name__)

    async def _run(self, user_id, session):
        client = TelegramClient(StringSession(session), self.cfg.api_id, self.cfg.api_hash,
                                flood_sleep_threshold=60)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            raise RuntimeError("Session is no longer authorized")

        row = await self.states.find_one({"_id": user_id}) or {}
        state = {**new_state(), **row.get("data", {})}

        async def save():
            await self.states.update_one({"_id": user_id}, {"$set": {"data": state}}, upsert=True)

        @client.on(events.NewMessage(outgoing=True, forwards=False,
                   pattern=r"(?s)^\.(help|ping|alive|id|logout|shayari|afk|back|autoreply|react|stop)(?:\s+(.*))?$"))
        async def command(event):
            name, arg = event.pattern_match.group(1), (event.pattern_match.group(2) or "").strip()
            if name == "help":
                await event.edit(HELP)
            elif name == "alive":
                await event.edit("ELARA is running.")
            elif name == "id":
                await event.edit(f"Chat ID: {event.chat_id}")
            elif name == "ping":
                start = time.perf_counter()
                await event.edit("Pong…")
                await event.edit(f"Pong: {(time.perf_counter() - start) * 1000:.0f} ms")
            elif name == "logout":
                await event.edit("Disconnected. Session deleted.")
                await self.sessions.delete_one({"_id": user_id})
                await self.states.delete_one({"_id": user_id})
                self.clients.pop(user_id, None)
                await client.log_out()
            else:
                target = None
                replied = await event.get_reply_message()
                if replied and replied.sender_id and replied.sender_id != user_id:
                    sender = await replied.get_sender()
                    target = (replied.sender_id, getattr(sender, "first_name", None) or str(replied.sender_id))
                text = run_command(state, name, arg, event.chat_id, target, time.time())
                await save()
                await event.edit(text, parse_mode=None)

        @client.on(events.NewMessage(incoming=True))
        async def automate(event):
            sender = await event.get_sender()
            if not sender or getattr(sender, "bot", False) or getattr(sender, "support", False):
                return
            if event.sender_id in (user_id, 777000) or (event.is_channel and not event.is_group):
                return
            reply, emoji = incoming(state, event.chat_id, event.sender_id, event.raw_text,
                                    event.is_private, event.mentioned, time.time())
            if not (reply or emoji):
                return
            await save()
            try:
                if emoji:
                    await client(SendReactionRequest(peer=await event.get_input_chat(), msg_id=event.id,
                                                     reaction=[ReactionEmoji(emoticon=emoji)]))
                if reply:
                    await event.reply(reply, parse_mode=None)
            except Exception as exc:
                log.warning("Automation failed: %s", type(exc).__name__)

        old = self.clients.pop(user_id, None)
        if old:
            await old.disconnect()
        self.clients[user_id] = client

    async def close(self):
        for client in list(self.clients.values()):
            await client.disconnect()
