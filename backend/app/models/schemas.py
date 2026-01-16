from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ChannelType(str, Enum):
    WEB = "web"
    MOBILE = "mobile"
    POS = "pos"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Location(BaseModel):
    city: str
    country: str
    lat: float
    lng: float


class TransactionIngest(BaseModel):
    txn_id: str
    source_account: str
    dest_account: Optional[str] = None
    merchant_id: Optional[str] = None
    amount: float = Field(gt=0)
    currency: str = "USD"
    timestamp: datetime
    device_id: str
    ip_address: str
    location: Location
    channel: ChannelType


class TransactionResponse(BaseModel):
    txn_id: str
    status: str = "accepted"
    message: str = "Transaction queued for processing"


class ContributingFactor(BaseModel):
    factor: str
    weight: float
    description: Optional[str] = None


class FraudScoreResponse(BaseModel):
    txn_id: str
    fraud_probability: float
    risk_level: RiskLevel
    contributing_factors: List[ContributingFactor]
    model_version: str
    inference_time_ms: float


class ImportantNode(BaseModel):
    node_id: str
    type: str
    importance: float
    properties: Optional[dict] = None


class ImportantEdge(BaseModel):
    source: str
    target: str
    type: str
    importance: float


class ExplanationSubgraph(BaseModel):
    nodes: List[dict]
    edges: List[dict]


class ExplanationResponse(BaseModel):
    txn_id: str
    explanation: dict
    human_readable: str


class FraudRing(BaseModel):
    ring_id: str
    size: int
    total_volume: float
    pattern_type: str
    members: List[str]
    risk_score: float
    detected_at: datetime


class FraudRingsResponse(BaseModel):
    rings: List[FraudRing]
    algorithm: str
    execution_time_ms: float


class AlertEvent(BaseModel):
    event_type: str
    timestamp: datetime
    data: dict


class HealthResponse(BaseModel):
    status: str
    neo4j: str
    redis: str
    model_loaded: bool
