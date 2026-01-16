from fastapi import APIRouter, HTTPException

from app.models.schemas import FraudScoreResponse, TransactionIngest, ChannelType, Location
from app.services.fraud_analyzer import fraud_analyzer
from app.core.neo4j_client import neo4j_client
from datetime import datetime

router = APIRouter()


@router.get("/score/{txn_id}", response_model=FraudScoreResponse)
async def get_fraud_score(txn_id: str):
    """
    Get the fraud score for a transaction.
    If not already computed, computes it on-demand.
    """
    # Try to get transaction from graph
    query = """
    MATCH (t:Transaction {txn_id: $txn_id})
    OPTIONAL MATCH (source:Account)-[:INITIATED]->(t)
    OPTIONAL MATCH (t)-[:OCCURRED_AT]->(loc:Location)
    OPTIONAL MATCH (source)-[:LOGGED_FROM]->(d:Device)
    OPTIONAL MATCH (source)-[:CONNECTED_FROM]->(ip:IP)
    RETURN t, source, loc, d, ip
    """
    result = await neo4j_client.execute_query(query, {"txn_id": txn_id})

    if not result or not result[0].get("t"):
        raise HTTPException(status_code=404, detail=f"Transaction {txn_id} not found")

    data = result[0]
    txn_data = data["t"]
    source_data = data.get("source", {})
    loc_data = data.get("loc", {})
    device_data = data.get("d", {})
    ip_data = data.get("ip", {})

    # Reconstruct transaction for analysis
    txn = TransactionIngest(
        txn_id=txn_id,
        source_account=source_data.get("account_id", "unknown"),
        amount=txn_data.get("amount", 0),
        currency=txn_data.get("currency", "USD"),
        timestamp=datetime.fromisoformat(str(txn_data.get("timestamp", datetime.now()))),
        device_id=device_data.get("device_id", "unknown"),
        ip_address=ip_data.get("address", "0.0.0.0"),
        location=Location(
            city=loc_data.get("city", "Unknown"),
            country=loc_data.get("country", "Unknown"),
            lat=loc_data.get("lat", 0.0),
            lng=loc_data.get("lng", 0.0),
        ),
        channel=ChannelType(txn_data.get("channel", "web")),
    )

    return await fraud_analyzer.analyze_transaction(txn)
