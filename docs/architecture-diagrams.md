# Architecture Diagrams

## System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        FE[Next.js Frontend]
        Mobile[Mobile App]
    end

    subgraph "API Gateway"
        NGINX[NGINX Gateway]
        RL[Rate Limiter]
        AUTH[JWT Auth]
    end

    subgraph "Application Layer"
        API[FastAPI Backend]
        WS[WebSocket Server]
        CELERY[Celery Workers]
    end

    subgraph "AI/ML Layer"
        PARENT[Parent Model - CatBoost]
        CHILD[Child Model - XGBoost]
        SUBCHILD[Sub-child Model - LightGBM]
        GPT[GPT-4 Copilot]
        SHAP[SHAP Explainer]
        AGENTS[Multi-Agent Orchestrator]
    end

    subgraph "Service Layer"
        EDI[EDI Parser]
        VAL[Validation Engine]
        PTL[PTL Engine]
        WF[Workflow Engine]
        PAYER[Payer Intelligence]
        REV[Revenue Forecast]
        FIX[Auto-Fix Engine]
    end

    subgraph "Data Layer"
        MSSQL[(SQL Server)]
        REDIS[(Redis Cache)]
        RABBIT[(RabbitMQ)]
    end

    subgraph "Monitoring"
        PROM[Prometheus]
        GRAF[Grafana]
        ELK[ELK Stack]
    end

    FE --> NGINX
    Mobile --> NGINX
    NGINX --> RL --> AUTH --> API
    NGINX --> WS
    API --> CELERY
    API --> EDI & VAL & PTL & WF & PAYER & REV & FIX
    API --> PARENT & CHILD & SUBCHILD
    API --> GPT & SHAP & AGENTS
    API --> MSSQL & REDIS
    CELERY --> RABBIT
    CELERY --> MSSQL
    API --> PROM
    PROM --> GRAF
    API --> ELK
```

## Claim Processing Flow

```mermaid
sequenceDiagram
    participant U as User/EDI
    participant GW as API Gateway
    participant API as FastAPI
    participant EDI as EDI Parser
    participant VAL as Validator
    participant ML as ML Pipeline
    participant GPT as GPT Copilot
    participant WF as Workflow
    participant DB as Database

    U->>GW: Submit Claim/EDI
    GW->>API: Authenticated Request
    API->>EDI: Parse EDI 837
    EDI-->>API: Structured Claim
    API->>VAL: Validate Claim
    VAL-->>API: Validation Results
    API->>DB: Store Claim

    API->>ML: Feature Engineering
    ML->>ML: Parent Model (Accept/Deny)
    ML->>ML: Child Model (Category)
    ML->>ML: Sub-child (Exact Code)
    ML-->>API: Prediction + Confidence

    alt High Denial Risk
        API->>GPT: Generate Explanation
        GPT-->>API: Recommendations
        API->>WF: Route to Queue
        WF-->>API: Task Created
    else Low Risk
        API->>WF: Auto-Submit
    end

    API-->>U: Response + Predictions
```

## Multi-Agent AI Architecture

```mermaid
graph LR
    subgraph "Agent Orchestrator"
        direction TB
        A1[Validator Agent]
        A2[Predictor Agent]
        A3[Coder Agent]
        A4[Payer Agent]
        A5[Fix Agent]
        A6[Copilot Agent]
        A7[Workflow Agent]
    end

    CLAIM[Claim Input] --> A1
    A1 -->|Valid| A2
    A1 -->|Invalid| A5
    A2 --> A3
    A3 --> A4
    A4 --> A5
    A5 --> A6
    A6 --> A7
    A7 -->|Submit| OUT1[Auto-Submit]
    A7 -->|Review| OUT2[Human Review]
    A7 -->|Fix| OUT3[Auto-Fix & Resubmit]
    A7 -->|Escalate| OUT4[Escalation Queue]
```

## Multi-Tenant Architecture

```mermaid
graph TB
    subgraph "Tenant A - Hospital"
        TA_USER[Users]
        TA_CLAIMS[Claims]
        TA_MODELS[Custom Models]
    end

    subgraph "Tenant B - RCM Company"
        TB_USER[Users]
        TB_CLAIMS[Claims]
        TB_MODELS[Custom Models]
    end

    subgraph "Shared Platform"
        AUTH[Auth & RBAC]
        API[API Layer]
        ML[ML Engine]
        INFRA[Infrastructure]
    end

    subgraph "Data Isolation"
        DB[(Tenant-scoped DB)]
        CACHE[(Isolated Cache)]
    end

    TA_USER & TB_USER --> AUTH
    AUTH --> API
    API --> ML
    API --> DB & CACHE
    TA_CLAIMS & TB_CLAIMS --> DB
```

## Deployment Architecture

```mermaid
graph TB
    subgraph "Kubernetes Cluster"
        subgraph "Ingress"
            ING[NGINX Ingress Controller]
        end

        subgraph "Frontend Pods"
            FE1[Next.js Pod 1]
            FE2[Next.js Pod 2]
        end

        subgraph "Backend Pods"
            BE1[FastAPI Pod 1]
            BE2[FastAPI Pod 2]
            BE3[FastAPI Pod 3]
        end

        subgraph "Worker Pods"
            W1[Celery Worker 1]
            W2[Celery Worker 2]
        end

        subgraph "Data Tier"
            MSSQL[(SQL Server StatefulSet)]
            REDIS[(Redis)]
            RABBIT[(RabbitMQ)]
        end

        subgraph "Monitoring"
            PROM[Prometheus]
            GRAF[Grafana]
        end

        HPA[Horizontal Pod Autoscaler]
    end

    USERS[Users] --> ING
    ING --> FE1 & FE2
    ING --> BE1 & BE2 & BE3
    BE1 & BE2 & BE3 --> MSSQL & REDIS & RABBIT
    W1 & W2 --> RABBIT & MSSQL
    HPA --> BE1 & BE2 & BE3
    BE1 --> PROM --> GRAF
```

## CI/CD Pipeline

```mermaid
graph LR
    DEV[Developer] -->|Push| GH[GitHub]
    GH -->|Trigger| CI[GitHub Actions]

    subgraph "CI Pipeline"
        CI --> TEST[Run Tests]
        TEST --> LINT[Lint & Security Scan]
        LINT --> BUILD[Docker Build]
        BUILD --> PUSH[Push to GHCR]
    end

    subgraph "CD Pipeline"
        PUSH --> STAGE[Deploy Staging]
        STAGE --> SMOKE[Smoke Tests]
        SMOKE --> PROD[Deploy Production]
        PROD --> MONITOR[Monitor]
    end
```

## Revenue Intelligence Flow

```mermaid
graph TB
    subgraph "Data Sources"
        CLAIMS[Claims Data]
        DENIALS[Denial History]
        PAYER[Payer Behavior]
        AR[AR Aging Data]
    end

    subgraph "Intelligence Engine"
        FORECAST[Revenue Forecaster]
        FTPR[FTPR Predictor]
        RISK[Risk Assessor]
        COLLECTION[Collection Probability]
    end

    subgraph "Outputs"
        DASH[Executive Dashboard]
        ALERTS[Risk Alerts]
        REPORTS[Revenue Reports]
        KPI[KPI Cards]
    end

    CLAIMS & DENIALS & PAYER & AR --> FORECAST & FTPR & RISK & COLLECTION
    FORECAST & FTPR & RISK & COLLECTION --> DASH & ALERTS & REPORTS & KPI
```
