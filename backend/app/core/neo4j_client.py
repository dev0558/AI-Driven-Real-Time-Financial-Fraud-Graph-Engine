from neo4j import AsyncGraphDatabase
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


class Neo4jClient:
    _instance: Optional["Neo4jClient"] = None
    _driver = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def connect(self):
        if self._driver is None:
            settings = get_settings()
            self._driver = AsyncGraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password)
            )
            logger.info("Connected to Neo4j")

    async def close(self):
        if self._driver:
            await self._driver.close()
            self._driver = None
            logger.info("Disconnected from Neo4j")

    @asynccontextmanager
    async def session(self):
        if self._driver is None:
            await self.connect()
        async with self._driver.session() as session:
            yield session

    async def health_check(self) -> bool:
        try:
            async with self.session() as session:
                await session.run("RETURN 1")
            return True
        except Exception as e:
            logger.error(f"Neo4j health check failed: {e}")
            return False

    async def execute_query(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        async with self.session() as session:
            result = await session.run(query, parameters or {})
            return [record.data() async for record in result]

    async def execute_write(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> None:
        async with self.session() as session:
            await session.run(query, parameters or {})


neo4j_client = Neo4jClient()
