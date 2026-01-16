# AI-Driven Real-Time Financial Fraud Graph Engine

A production-grade fraud detection system using graph analysis to model relationships between financial entities and detect fraud patterns in real-time.

## Architecture

- **Backend**: FastAPI (async Python)
- **Frontend**: Next.js 14 + React + TypeScript
- **Graph Database**: Neo4j
- **Queue**: Redis for real-time transaction ingestion
- **Visualization**: vis-network for graph rendering

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/       # API endpoints
│   │   ├── core/             # Neo4j and Redis clients
│   │   ├── models/           # Pydantic schemas
│   │   └── services/         # Business logic (fraud analyzer)
│   └── tests/                # Unit tests
├── frontend/
│   └── src/
│       ├── app/              # Next.js pages (dashboard, graph, alerts)
│       ├── components/       # React components
│       ├── hooks/            # WebSocket hooks
│       └── lib/              # API client
├── docker-compose.yml        # Full stack deployment
└── README.md
```

## Quick Start

### Option 1: Docker (Recommended)

```bash
# Start all services
docker-compose up -d

# Frontend: http://localhost:3000
# API: http://localhost:8000
# Neo4j Browser: http://localhost:7474 (neo4j/fraudengine123)
```

### Option 2: Local Development

**Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Frontend Features

| Page | Description |
|------|-------------|
| Dashboard (`/`) | Live transaction feed, stats, fraud scores, graph preview |
| Graph Explorer (`/graph`) | Interactive fraud ring visualization with vis.js |
| Alerts (`/alerts`) | Alert management with filtering and status updates |

## API Endpoints

- `POST /api/v1/ingest` - Ingest transactions for fraud analysis
- `GET /api/v1/score/{txn_id}` - Get fraud score for a transaction
- `GET /health` - Health check

## Running Tests

```bash
cd backend
pytest tests/ -v
```

## License

MIT
