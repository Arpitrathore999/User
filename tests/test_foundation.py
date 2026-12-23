import unittest

from config import ConfigError, load_config

ENV = {"API_ID": "1", "API_HASH": "h", "BOT_TOKEN": "t", "MONGO_URI": "mongodb://x",
       "SESSION_ENCRYPTION_KEY": "k"}


class ConfigTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(load_config(ENV).port, 8000)

    def test_missing(self):
        with self.assertRaisesRegex(ConfigError, "BOT_TOKEN"):
            load_config({**ENV, "BOT_TOKEN": ""})

    def test_bad_values(self):
        for bad in ({"API_ID": "abc"}, {"DASHBOARD_URL": "http://x"}):
            with self.assertRaises(ConfigError):
                load_config({**ENV, **bad})


if __name__ == "__main__":
    unittest.main()
