import redis.asyncio as redis
from typing import Optional
import json
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


class RedisClient:
    _instance: Optional["RedisClient"] = None
    _client: Optional[redis.Redis] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def connect(self):
        if self._client is None:
            settings = get_settings()
            self._client = redis.from_url(settings.redis_url)
            logger.info("Connected to Redis")

    async def close(self):
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("Disconnected from Redis")

    async def health_check(self) -> bool:
        try:
            if self._client is None:
                await self.connect()
            await self._client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False

    async def push_transaction(self, txn_data: dict) -> None:
        if self._client is None:
            await self.connect()
        await self._client.lpush("transactions:queue", json.dumps(txn_data))

    async def pop_transaction(self) -> Optional[dict]:
        if self._client is None:
            await self.connect()
        data = await self._client.rpop("transactions:queue")
        if data:
            return json.loads(data)
        return None

    async def publish_alert(self, channel: str, message: dict) -> None:
        if self._client is None:
            await self.connect()
        await self._client.publish(channel, json.dumps(message))

    async def set_cache(self, key: str, value: dict, ttl: int = 300) -> None:
        if self._client is None:
            await self.connect()
        await self._client.setex(key, ttl, json.dumps(value))

    async def get_cache(self, key: str) -> Optional[dict]:
        if self._client is None:
            await self.connect()
        data = await self._client.get(key)
        if data:
            return json.loads(data)
        return None


redis_client = RedisClient()
