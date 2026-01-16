# AI-Driven Real-Time Financial Fraud Graph Engine

A production-grade fraud detection system using graph analysis to model relationships between financial entities and detect fraud patterns in real-time.

## Architecture

- **Backend**: FastAPI (async Python)
- **Graph Database**: Neo4j
- **Queue**: Redis for real-time transaction ingestion
- **ML**: Graph-based analysis with extensible scoring engine

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/       # API endpoints
│   │   ├── core/             # Neo4j and Redis clients
│   │   ├── models/           # Pydantic schemas
│   │   └── services/         # Business logic
│   └── tests/                # Unit tests
├── docker-compose.yml        # Full stack deployment
└── README.md
```

## Quick Start

```bash
# Start all services
docker-compose up -d

# API available at http://localhost:8000
# Neo4j browser at http://localhost:7474
```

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
