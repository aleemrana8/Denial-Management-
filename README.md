# AI Healthcare Denial Prediction & Prevention Platform

Enterprise-grade AI-powered platform for healthcare Revenue Cycle Management (RCM).

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                  Next.js 14 Frontend (TypeScript)                │
│  Dashboard │ Claims │ Predictions │ Workflow │ Pipeline │ EDI   │
│  React Flow Visualizations │ Framer Motion │ Tailwind Dark UI   │
└──────────────────────────────┬──────────────────────────────────┘
                               │ REST / WebSocket
┌──────────────────────────────┴──────────────────────────────────┐
│                     FastAPI Backend (Python)                     │
│  Auth │ Claims API │ Prediction API │ Dashboard API │ EDI API   │
└────┬──────────┬──────────┬──────────┬───────────────────────────┘
     │          │          │          │
┌────┴───┐ ┌───┴────┐ ┌───┴────┐ ┌───┴────────────┐
│SQL     │ │Redis   │ │ML      │ │GPT-4 / LangChain│
│Server  │ │Queue   │ │Models  │ │Suggestion Engine│
└────────┘ └────────┘ └────────┘ └─────────────────┘
```

## ML Pipeline

```
EDI 837 Claim File
       ↓
EDI Parser Engine → Structured JSON
       ↓
Data Cleaning & Feature Engineering
       ↓
Rule Validation Engine
       ↓
Parent Model (Accepted vs Denied) ─── CatBoost/XGBoost
       ↓ if denied
Child Model (Denial Category) ─────── authorization | modifier | eligibility | ...
       ↓
Sub-Child Model (Denial Code) ──────── N290 | MA04 | N294 | M76 | N823 | N259
       ↓
PTL Soft Denial Detection
       ↓
GPT-4 Recommendation Engine
       ↓
Dashboard & Resubmission
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 + React 18 + TypeScript + Tailwind CSS + React Flow + Framer Motion + Recharts |
| Backend | FastAPI + Python 3.11 |
| Database | SQL Server 2022 |
| ML/AI | CatBoost, XGBoost, scikit-learn, SHAP |
| LLM | GPT-4 via LangChain |
| Queue | Celery + Redis |
| Infra | Docker + Kubernetes |
| CI/CD | GitHub Actions |
| Monitoring | Prometheus + Grafana |
| Telemetry | Mixpanel |

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # REST endpoints
│   │   ├── core/               # Config, security, logging
│   │   ├── db/models/          # SQLAlchemy models
│   │   ├── ml/                 # Training & inference
│   │   └── services/           # EDI parser, pipeline, PTL, GPT
│   ├── tests/                  # Pytest suite
│   ├── alembic/                # DB migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                # API client
│   │   ├── components/         # Layout, shared components
│   │   ├── pages/              # Dashboard, Claims, Predictions, etc.
│   │   ├── store/              # Zustand auth store
│   │   └── types/              # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
├── database/
│   └── schema.sql              # SQL Server schema
├── k8s/                        # Kubernetes manifests
├── monitoring/                 # Prometheus config
├── .github/workflows/          # CI/CD pipeline
└── docker-compose.yml
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

### Run with Docker

```bash
# Clone & start
git clone https://github.com/aleemrana8/Denial-Management-.git
cd Denial-Management-

# Copy environment
cp backend/.env.example backend/.env
# Edit backend/.env with your credentials

# Start all services
docker-compose up -d

# Access
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000/api/v1/docs
# Grafana: http://localhost:3001
```

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Tests:**
```bash
cd backend
pytest tests/ -v --cov=app
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Login |
| GET | `/api/v1/claims/` | List claims (paginated) |
| POST | `/api/v1/claims/` | Create claim |
| POST | `/api/v1/claims/batch` | Batch create claims |
| POST | `/api/v1/predictions/predict` | Single claim prediction |
| POST | `/api/v1/predictions/predict/batch` | Batch prediction |
| GET | `/api/v1/predictions/explain/{id}` | SHAP explanation |
| GET | `/api/v1/dashboard/kpi` | KPI metrics |
| GET | `/api/v1/dashboard/denial-trends` | Denial trends |
| GET | `/api/v1/dashboard/ar-aging` | AR aging buckets |
| GET | `/api/v1/dashboard/ptl-queue` | PTL priority queue |
| POST | `/api/v1/edi/parse` | Parse EDI 837 |
| POST | `/api/v1/edi/parse/file` | Parse EDI file upload |
| GET | `/api/v1/system/health` | Health check |
| WS | `/ws/predictions` | Real-time prediction stream |
| WS | `/ws/dashboard` | Real-time dashboard updates |

## Security (HIPAA Compliance)

- JWT authentication with role-based access control
- Non-root Docker containers
- TLS encryption via Ingress
- Audit logging for all data access
- Security headers (CSP, HSTS, X-Frame-Options)
- Secrets management via K8s secrets
- PHI data encryption at rest and in transit

## Dashboards

1. **Executive KPI** — Total claims, denial rate, revenue, collection rate
2. **Claims Analysis** — Filterable claims table with predictions
3. **AR Aging** — Accounts receivable aging buckets with visual breakdown
4. **PTL Queue** — Priority queue of at-risk claims sorted by risk score
5. **Predictions** — Interactive denial prediction with AI recommendations
6. **EDI Parser** — Parse raw EDI 837 files into structured data

## License

Proprietary — All rights reserved.
