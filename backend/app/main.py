from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.neo4j_client import neo4j_client
from app.core.redis_client import redis_client
from app.api.routes import health, ingest, score, graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Fraud Graph Engine...")
    await neo4j_client.connect()
    await redis_client.connect()
    logger.info("Connected to databases")
    yield
    # Shutdown
    logger.info("Shutting down...")
    await neo4j_client.close()
    await redis_client.close()


app = FastAPI(
    title="AI-Driven Fraud Graph Engine",
    description="Real-time financial fraud detection using Graph Neural Networks",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(health.router, tags=["Health"])
app.include_router(ingest.router, prefix="/api/v1", tags=["Transactions"])
app.include_router(score.router, prefix="/api/v1", tags=["Fraud Scoring"])
app.include_router(graph.router, prefix="/api/v1", tags=["Graph"])


@app.get("/")
async def root():
    return {
        "name": "AI-Driven Fraud Graph Engine",
        "version": "1.0.0",
        "status": "running",
    }
