"""Phone OTP + 2FA login for Telethon and Pyrogram. Codes and passwords are never stored or logged."""
import secrets
import time

TTL, MAX_TRIES, MAX_PENDING, COOLDOWN = 300, 5, 50, 60


class LoginError(Exception):
    pass


class NeedPassword(Exception):
    pass


class TelethonLogin:
    def __init__(self, api_id, api_hash):
        from telethon import TelegramClient
        from telethon.sessions import StringSession
        self.c = TelegramClient(StringSession(), api_id, api_hash)

    async def send_code(self, phone):
        await self.c.connect()
        self.phone = phone
        self.hash = (await self.c.send_code_request(phone)).phone_code_hash

    async def verify(self, code=None, password=None):
        from telethon.errors import SessionPasswordNeededError
        try:
            if password:
                await self.c.sign_in(password=password)
            else:
                await self.c.sign_in(self.phone, code, phone_code_hash=self.hash)
        except SessionPasswordNeededError:
            raise NeedPassword from None
        return (await self.c.get_me()).id

    async def export(self):
        return self.c.session.save()

    async def send_self(self, text):
        await self.c.send_message("me", text, parse_mode=None)

    async def close(self):
        await self.c.disconnect()


class PyrogramLogin:
    def __init__(self, api_id, api_hash):
        from pyrogram import Client
        self.c = Client("gen", api_id=api_id, api_hash=api_hash, in_memory=True)

    async def send_code(self, phone):
        await self.c.connect()
        self.phone = phone
        self.hash = (await self.c.send_code(phone)).phone_code_hash

    async def verify(self, code=None, password=None):
        from pyrogram.errors import SessionPasswordNeeded
        try:
            if password:
                await self.c.check_password(password)
            else:
                await self.c.sign_in(self.phone, self.hash, code)
        except SessionPasswordNeeded:
            raise NeedPassword from None
        me = await self.c.get_me()
        return me.id

    async def export(self):
        return await self.c.export_session_string()

    async def send_self(self, text):
        await self.c.send_message("me", text)

    async def close(self):
        await self.c.disconnect()


class LoginManager:
    def __init__(self, factories, on_userbot, clock=time.monotonic):
        self.factories, self.on_userbot, self.clock = factories, on_userbot, clock
        self.pending, self.recent = {}, {}

    async def _drop(self, cid):
        item = self.pending.pop(cid, None)
        if item:
            try:
                await item["client"].close()
            except Exception:
                pass

    async def cleanup(self):
        now = self.clock()
        for cid in [c for c, i in self.pending.items() if i["expires"] < now]:
            await self._drop(cid)
        self.recent = {p: t for p, t in self.recent.items() if now - t < COOLDOWN}

    async def start(self, phone, mode):
        await self.cleanup()
        if mode not in ("telethon", "pyrogram", "userbot"):
            raise LoginError("Unknown option")
        if not (phone.startswith("+") and phone[1:].isdigit() and 8 <= len(phone) <= 16):
            raise LoginError("Enter the number with country code, like +919876543210")
        if phone in self.recent or len(self.pending) >= MAX_PENDING:
            raise LoginError("Please wait a minute and try again")
        self.recent[phone] = self.clock()
        client = self.factories["pyrogram" if mode == "pyrogram" else "telethon"]()
        cid = secrets.token_urlsafe(24)
        self.pending[cid] = {"client": client, "mode": mode, "tries": 0, "need_pw": False,
                             "expires": self.clock() + TTL}
        try:
            await client.send_code(phone)
        except Exception as exc:
            await self._drop(cid)
            raise LoginError(f"Telegram rejected the request: {type(exc).__name__}") from None
        return cid

    async def verify(self, cid, code="", password=""):
        await self.cleanup()
        item = self.pending.get(cid)
        if not item:
            raise LoginError("Login expired. Start again")
        item["tries"] += 1
        if item["tries"] > MAX_TRIES:
            await self._drop(cid)
            raise LoginError("Too many attempts. Start again")
        client = item["client"]
        try:
            user_id = await client.verify(code=code.replace(" ", ""),
                                          password=password if item["need_pw"] else None)
        except NeedPassword:
            item["need_pw"] = True
            return "password"
        except Exception as exc:
            raise LoginError(f"Verification failed: {type(exc).__name__}") from None
        mode = item["mode"]
        self.pending.pop(cid)
        try:
            session = await client.export()
            if mode != "userbot":
                await client.send_self(
                    f"Your {mode.title()} string session. Never share it: it gives full access "
                    f"to your account. Revoke it in Settings → Devices.\n\n{session}")
        finally:
            await client.close()
        if mode == "userbot":
            await self.on_userbot(user_id, session)
        return "done"
