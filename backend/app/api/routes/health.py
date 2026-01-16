from fastapi import APIRouter

from app.core.neo4j_client import neo4j_client
from app.core.redis_client import redis_client
from app.models.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for service monitoring."""
    neo4j_healthy = await neo4j_client.health_check()
    redis_healthy = await redis_client.health_check()

    return HealthResponse(
        status="healthy" if neo4j_healthy and redis_healthy else "degraded",
        neo4j="connected" if neo4j_healthy else "disconnected",
        redis="connected" if redis_healthy else "disconnected",
        model_loaded=True,
    )
