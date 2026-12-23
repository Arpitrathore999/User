import logging

from pymongo import AsyncMongoClient

log = logging.getLogger("elara.db")


class Database:
    def __init__(self, uri: str, name: str):
        self.client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[name]

    async def ping(self) -> bool:
        try:
            await self.client.admin.command("ping")
            return True
        except Exception as exc:  # never log the URI
            log.warning("Database ping failed: %s", type(exc).__name__)
            return False

    async def close(self):
        await self.client.close()
