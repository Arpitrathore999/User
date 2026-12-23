import os
from dataclasses import dataclass

REQUIRED = ("API_ID", "API_HASH", "BOT_TOKEN", "MONGO_URI", "SESSION_ENCRYPTION_KEY")


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Config:
    api_id: int
    api_hash: str
    bot_token: str
    mongo_uri: str
    database_name: str
    dashboard_url: str
    port: int
    encryption_key: str


def load_config(env=os.environ) -> Config:
    missing = [k for k in REQUIRED if not env.get(k, "").strip()]
    if missing:
        raise ConfigError("Missing environment variables: " + ", ".join(missing))
    try:
        api_id, port = int(env["API_ID"]), int(env.get("PORT") or 8000)
    except ValueError:
        raise ConfigError("API_ID and PORT must be integers") from None
    url = env.get("DASHBOARD_URL", "https://t.me/OutlawXmusicBot/web").strip()
    if url and not url.startswith("https://"):
        raise ConfigError("DASHBOARD_URL must start with https://")
    return Config(api_id, env["API_HASH"].strip(), env["BOT_TOKEN"].strip(),
                  env["MONGO_URI"].strip(),
                  env.get("DATABASE_NAME") or "elara_userbot", url, port,
                  env["SESSION_ENCRYPTION_KEY"].strip())
