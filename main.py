import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Response

from bot import start_bot
from config import ConfigError, load_config
from database import Database
from login import LoginManager, PyrogramLogin, TelethonLogin
from userbot import UserbotManager
from web import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app(cfg) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        db = Database(cfg.mongo_uri, cfg.database_name)
        try:
            if not await db.ping():
                raise RuntimeError("Cannot reach MongoDB")
            userbots = UserbotManager(cfg, db)
            app.state.logins = LoginManager(
                {"telethon": lambda: TelethonLogin(cfg.api_id, cfg.api_hash),
                 "pyrogram": lambda: PyrogramLogin(cfg.api_id, cfg.api_hash)}, userbots.add)
            app.state.db, app.state.bot = db, await start_bot(cfg, db)
            await userbots.restore()
            try:
                yield
            finally:
                await userbots.close()
                await app.state.bot.disconnect()
        finally:
            await db.close()

    app = FastAPI(title="ELARA USERBOT", lifespan=lifespan)

    app.include_router(router)

    @app.get("/health")
    async def health():
        return {"ok": True}

    @app.get("/ready")
    async def ready(response: Response):
        db_ok, bot_ok = await app.state.db.ping(), app.state.bot.is_connected()
        response.status_code = 200 if db_ok and bot_ok else 503
        return {"database": db_ok, "bot": bot_ok}

    return app


if __name__ == "__main__":
    try:
        config = load_config()
    except ConfigError as error:
        sys.exit(f"Configuration error: {error}")
    uvicorn.run(create_app(config), host="0.0.0.0", port=config.port)
