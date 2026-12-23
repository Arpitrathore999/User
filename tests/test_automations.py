import unittest

from automations import command, incoming, new_state

T = 1_000_000


class Tests(unittest.TestCase):
    def test_shayari_scope_cooldown_and_off(self):
        s = new_state()
        command(s, "shayari", "", -100, (5, "Rahul"), T)
        self.assertTrue(incoming(s, -100, 5, "hi", False, False, T)[0])
        self.assertIsNone(incoming(s, -100, 5, "hi", False, False, T + 60)[0])
        self.assertIsNone(incoming(s, 5, 5, "hi", True, False, T)[0])
        self.assertIsNone(incoming(s, -100, 6, "hi", False, False, T)[0])
        command(s, "shayari", "off", -100, (5, "Rahul"), T)
        self.assertIsNone(incoming(s, -100, 5, "hi", False, False, T + 9999)[0])

    def test_afk_autoreply_and_stop(self):
        s = new_state()
        command(s, "autoreply", "add Hello | Hi!", 1, None, T)
        self.assertEqual(incoming(s, 1, 2, "hello", True, False, T)[0], "Hi!")
        command(s, "afk", "sleeping", 1, None, T)
        self.assertIn("sleeping", incoming(s, 1, 3, "yo", True, False, T)[0])
        self.assertIsNone(incoming(s, 1, 3, "yo", True, False, T + 5)[0])
        command(s, "stop", "", 1, None, T)
        self.assertEqual(incoming(s, 1, 4, "hello", True, False, T), (None, None))
