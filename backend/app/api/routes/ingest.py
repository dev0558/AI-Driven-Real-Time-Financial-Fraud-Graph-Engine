from fastapi import APIRouter, BackgroundTasks

from app.models.schemas import TransactionIngest, TransactionResponse
from app.core.redis_client import redis_client
from app.services.graph_service import graph_service
from app.services.fraud_analyzer import fraud_analyzer

router = APIRouter()


async def process_transaction(txn: TransactionIngest):
    """Background task to process a transaction."""
    # Create graph nodes and edges
    await graph_service.create_transaction_subgraph(txn)

    # Analyze for fraud
    score = await fraud_analyzer.analyze_transaction(txn)

    # If high risk, publish alert
    if score.fraud_probability >= 0.7:
        await redis_client.publish_alert(
            "fraud:alerts",
            {
                "event_type": "HIGH_RISK_TXN",
                "txn_id": txn.txn_id,
                "score": score.fraud_probability,
                "risk_level": score.risk_level.value,
            },
        )


@router.post("/ingest", response_model=TransactionResponse, status_code=202)
async def ingest_transaction(
    txn: TransactionIngest, background_tasks: BackgroundTasks
):
    """
    Ingest a new transaction for fraud analysis.
    Returns 202 Accepted immediately while processing continues in background.
    """
    # Queue for background processing
    background_tasks.add_task(process_transaction, txn)

    return TransactionResponse(
        txn_id=txn.txn_id,
        status="accepted",
        message="Transaction queued for processing",
    )
