import unittest

from login import LoginError, LoginManager, NeedPassword


class Fake:
    sent = None

    async def send_code(self, phone): pass
    async def verify(self, code=None, password=None):
        if code == "0": raise ValueError
        if not password: raise NeedPassword
        return 7
    async def export(self): return "SESSION"
    async def send_self(self, text): Fake.sent = text
    async def close(self): pass


class LoginTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.started, self.now = [], 0

        async def on_userbot(*args): self.started.append(args)
        self.m = LoginManager({"telethon": Fake, "pyrogram": Fake}, on_userbot, lambda: self.now)

    async def test_string_session_goes_to_saved_messages_only(self):
        cid = await self.m.start("+919876543210", "pyrogram")
        self.assertEqual(await self.m.verify(cid, "1"), "password")
        self.assertEqual(await self.m.verify(cid, password="p"), "done")
        self.assertIn("SESSION", Fake.sent)
        self.assertEqual(self.started, [])

    async def test_userbot_mode(self):
        cid = await self.m.start("+919876543210", "userbot")
        await self.m.verify(cid, "1")
        await self.m.verify(cid, password="p")
        self.assertEqual(self.started, [(7, "SESSION")])

    async def test_limits(self):
        cid = await self.m.start("+919876543210", "telethon")
        with self.assertRaises(LoginError):
            await self.m.start("+919876543210", "telethon")
        for _ in range(6):
            with self.assertRaises(LoginError):
                await self.m.verify(cid, "0")
        self.assertNotIn(cid, self.m.pending)
