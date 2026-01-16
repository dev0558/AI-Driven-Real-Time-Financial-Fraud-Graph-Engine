from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

from app.core.neo4j_client import neo4j_client

router = APIRouter()


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    riskScore: Optional[float] = None


class GraphEdge(BaseModel):
    from_: str
    to: str
    label: Optional[str] = None
    amount: Optional[float] = None

    class Config:
        # Allow 'from' as JSON key (reserved word in Python)
        populate_by_name = True
        json_schema_extra = {
            "example": {"from": "acc-001", "to": "dev-001", "label": "uses"}
        }

    def model_dump(self, **kwargs):
        # Override to use 'from' instead of 'from_' in JSON
        data = super().model_dump(**kwargs)
        data["from"] = data.pop("from_")
        return data


class GraphData(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


@router.get("/graph", response_model=GraphData)
async def get_graph_data():
    """
    Get graph data for visualization.
    Returns nodes (accounts, devices, IPs, merchants) and edges (relationships).
    """
    # Query all nodes and relationships from Neo4j
    query = """
    MATCH (n)
    WHERE n:Account OR n:Device OR n:IP OR n:Merchant OR n:Transaction
    OPTIONAL MATCH (n)-[r]->(m)
    WHERE m:Account OR m:Device OR m:IP OR m:Merchant OR m:Transaction
    RETURN
        labels(n)[0] as nodeType,
        n as node,
        type(r) as relType,
        m as targetNode,
        labels(m)[0] as targetType
    LIMIT 500
    """

    try:
        result = await neo4j_client.execute_query(query, {})

        nodes_map = {}
        edges = []

        for record in result:
            node = record.get("node", {})
            node_type = record.get("nodeType", "unknown")
            target_node = record.get("targetNode")
            target_type = record.get("targetType")
            rel_type = record.get("relType")

            # Add source node
            node_id = _get_node_id(node, node_type)
            if node_id and node_id not in nodes_map:
                nodes_map[node_id] = GraphNode(
                    id=node_id,
                    label=_get_node_label(node, node_type),
                    type=node_type.lower(),
                    riskScore=node.get("risk_score"),
                )

            # Add target node and edge
            if target_node and target_type:
                target_id = _get_node_id(target_node, target_type)
                if target_id and target_id not in nodes_map:
                    nodes_map[target_id] = GraphNode(
                        id=target_id,
                        label=_get_node_label(target_node, target_type),
                        type=target_type.lower(),
                        riskScore=target_node.get("risk_score"),
                    )

                if node_id and target_id and rel_type:
                    edge_label = _get_edge_label(rel_type, node)
                    edges.append(
                        GraphEdge(
                            from_=node_id,
                            to=target_id,
                            label=edge_label,
                            amount=node.get("amount"),
                        )
                    )

        return GraphData(nodes=list(nodes_map.values()), edges=edges)

    except Exception as e:
        # Return empty graph if Neo4j is unavailable
        print(f"Error fetching graph data: {e}")
        return GraphData(nodes=[], edges=[])


def _get_node_id(node: dict, node_type: str) -> str:
    """Extract the appropriate ID field based on node type."""
    id_fields = {
        "Account": "account_id",
        "Device": "device_id",
        "IP": "address",
        "Merchant": "merchant_id",
        "Transaction": "txn_id",
    }
    field = id_fields.get(node_type, "id")
    return node.get(field, node.get("id", ""))


def _get_node_label(node: dict, node_type: str) -> str:
    """Generate a human-readable label for the node."""
    node_id = _get_node_id(node, node_type)
    if node_type == "IP":
        return node_id
    if node_type == "Merchant":
        return node.get("name", node_id)
    return f"{node_type} {node_id[-6:]}" if len(node_id) > 6 else f"{node_type} {node_id}"


def _get_edge_label(rel_type: str, node: dict) -> str:
    """Generate a label for the edge."""
    labels = {
        "INITIATED": "initiated",
        "LOGGED_FROM": "uses",
        "CONNECTED_FROM": "connects",
        "TRANSACTED_AT": "at",
        "TRANSFERRED_TO": "${:,.0f}".format(node.get("amount", 0)) if node.get("amount") else "transfer",
    }
    return labels.get(rel_type, rel_type.lower().replace("_", " "))
