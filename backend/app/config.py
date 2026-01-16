from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "fraudengine123"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # API
    api_key: str = "dev-api-key-change-in-production"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Model
    model_path: str = "./ml/checkpoints/fraud_gnn_v1.pt"
    fraud_threshold: float = 0.7
    high_risk_threshold: float = 0.85

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
