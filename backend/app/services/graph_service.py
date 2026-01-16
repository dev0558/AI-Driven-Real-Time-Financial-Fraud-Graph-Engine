from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from app.core.neo4j_client import neo4j_client
from app.models.schemas import TransactionIngest

logger = logging.getLogger(__name__)


class GraphService:
    async def create_transaction_subgraph(self, txn: TransactionIngest) -> None:
        """Create or update all nodes and edges for a transaction."""
        # Create Account nodes
        await self._create_or_update_account(txn.source_account)
        if txn.dest_account:
            await self._create_or_update_account(txn.dest_account)

        # Create Device node
        await self._create_or_update_device(txn.device_id)

        # Create IP node
        await self._create_or_update_ip(txn.ip_address)

        # Create Location node
        await self._create_or_update_location(txn.location)

        # Create Merchant node if applicable
        if txn.merchant_id:
            await self._create_or_update_merchant(txn.merchant_id)

        # Create Transaction node and edges
        await self._create_transaction_with_edges(txn)

    async def _create_or_update_account(self, account_id: str) -> None:
        query = """
        MERGE (a:Account {account_id: $account_id})
        ON CREATE SET a.created_at = datetime(), a.risk_score = 0.0, a.is_fraud = false
        """
        await neo4j_client.execute_write(query, {"account_id": account_id})

    async def _create_or_update_device(self, device_id: str) -> None:
        query = """
        MERGE (d:Device {device_id: $device_id})
        ON CREATE SET d.first_seen = datetime()
        """
        await neo4j_client.execute_write(query, {"device_id": device_id})

    async def _create_or_update_ip(self, ip_address: str) -> None:
        query = """
        MERGE (i:IP {address: $ip_address})
        ON CREATE SET i.first_seen = datetime(), i.is_vpn = false, i.is_tor = false
        """
        await neo4j_client.execute_write(query, {"ip_address": ip_address})

    async def _create_or_update_location(self, location) -> None:
        location_id = f"{location.city}_{location.country}".lower().replace(" ", "_")
        query = """
        MERGE (l:Location {location_id: $location_id})
        ON CREATE SET l.city = $city, l.country = $country, l.lat = $lat, l.lng = $lng
        """
        await neo4j_client.execute_write(
            query,
            {
                "location_id": location_id,
                "city": location.city,
                "country": location.country,
                "lat": location.lat,
                "lng": location.lng,
            },
        )

    async def _create_or_update_merchant(self, merchant_id: str) -> None:
        query = """
        MERGE (m:Merchant {merchant_id: $merchant_id})
        ON CREATE SET m.created_at = datetime(), m.risk_tier = 'standard'
        """
        await neo4j_client.execute_write(query, {"merchant_id": merchant_id})

    async def _create_transaction_with_edges(self, txn: TransactionIngest) -> None:
        location_id = f"{txn.location.city}_{txn.location.country}".lower().replace(
            " ", "_"
        )

        query = """
        MATCH (source:Account {account_id: $source_account})
        MATCH (device:Device {device_id: $device_id})
        MATCH (ip:IP {address: $ip_address})
        MATCH (loc:Location {location_id: $location_id})

        CREATE (t:Transaction {
            txn_id: $txn_id,
            amount: $amount,
            currency: $currency,
            timestamp: datetime($timestamp),
            channel: $channel
        })

        CREATE (source)-[:INITIATED]->(t)
        CREATE (t)-[:OCCURRED_AT]->(loc)
        CREATE (source)-[:LOGGED_FROM {timestamp: datetime($timestamp)}]->(device)
        CREATE (source)-[:CONNECTED_FROM {timestamp: datetime($timestamp)}]->(ip)

        WITH t, source
        OPTIONAL MATCH (dest:Account {account_id: $dest_account})
        WHERE $dest_account IS NOT NULL
        FOREACH (d IN CASE WHEN dest IS NOT NULL THEN [dest] ELSE [] END |
            CREATE (source)-[:SENT_TO {amount: $amount, timestamp: datetime($timestamp)}]->(d)
        )

        WITH t
        OPTIONAL MATCH (m:Merchant {merchant_id: $merchant_id})
        WHERE $merchant_id IS NOT NULL
        FOREACH (merchant IN CASE WHEN m IS NOT NULL THEN [m] ELSE [] END |
            CREATE (t)-[:TRANSACTED_WITH]->(merchant)
        )
        """
        await neo4j_client.execute_write(
            query,
            {
                "txn_id": txn.txn_id,
                "source_account": txn.source_account,
                "dest_account": txn.dest_account,
                "merchant_id": txn.merchant_id,
                "amount": txn.amount,
                "currency": txn.currency,
                "timestamp": txn.timestamp.isoformat(),
                "device_id": txn.device_id,
                "ip_address": txn.ip_address,
                "location_id": location_id,
                "channel": txn.channel.value,
            },
        )

    async def get_account_neighborhood(
        self, account_id: str, hops: int = 2
    ) -> Dict[str, Any]:
        """Get k-hop neighborhood of an account."""
        query = """
        MATCH path = (a:Account {account_id: $account_id})-[*1..$hops]-(connected)
        RETURN collect(DISTINCT connected) as nodes,
               collect(DISTINCT relationships(path)) as edges
        """
        result = await neo4j_client.execute_query(
            query, {"account_id": account_id, "hops": hops}
        )
        return result[0] if result else {"nodes": [], "edges": []}

    async def get_transaction_context(self, txn_id: str) -> Dict[str, Any]:
        """Get full context around a transaction."""
        query = """
        MATCH (t:Transaction {txn_id: $txn_id})
        OPTIONAL MATCH (source:Account)-[:INITIATED]->(t)
        OPTIONAL MATCH (t)-[:OCCURRED_AT]->(loc:Location)
        OPTIONAL MATCH (t)-[:TRANSACTED_WITH]->(m:Merchant)
        OPTIONAL MATCH (source)-[:LOGGED_FROM]->(d:Device)
        OPTIONAL MATCH (source)-[:CONNECTED_FROM]->(ip:IP)
        OPTIONAL MATCH (source)-[:SENT_TO]->(dest:Account)
        RETURN t, source, dest, loc, m, d, ip
        """
        result = await neo4j_client.execute_query(query, {"txn_id": txn_id})
        return result[0] if result else {}

    async def get_accounts_sharing_device(self, device_id: str) -> List[str]:
        """Find all accounts that have used a specific device."""
        query = """
        MATCH (a:Account)-[:LOGGED_FROM]->(d:Device {device_id: $device_id})
        RETURN collect(DISTINCT a.account_id) as accounts
        """
        result = await neo4j_client.execute_query(query, {"device_id": device_id})
        return result[0]["accounts"] if result else []

    async def get_accounts_sharing_ip(self, ip_address: str) -> List[str]:
        """Find all accounts that have used a specific IP."""
        query = """
        MATCH (a:Account)-[:CONNECTED_FROM]->(i:IP {address: $ip_address})
        RETURN collect(DISTINCT a.account_id) as accounts
        """
        result = await neo4j_client.execute_query(query, {"ip_address": ip_address})
        return result[0]["accounts"] if result else []

    async def get_transaction_velocity(
        self, account_id: str, hours: int = 24
    ) -> Dict[str, Any]:
        """Get transaction velocity metrics for an account."""
        query = """
        MATCH (a:Account {account_id: $account_id})-[:INITIATED]->(t:Transaction)
        WHERE t.timestamp > datetime() - duration({hours: $hours})
        RETURN count(t) as txn_count,
               sum(t.amount) as total_amount,
               avg(t.amount) as avg_amount,
               collect(t.amount) as amounts
        """
        result = await neo4j_client.execute_query(
            query, {"account_id": account_id, "hours": hours}
        )
        return result[0] if result else {"txn_count": 0, "total_amount": 0}


graph_service = GraphService()
