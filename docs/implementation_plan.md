# AI-Powered Backend “Trust & Scoring Platform” Implementation Plan

This document outlines the technical design, directory structure, and phase-wise implementation strategy for the Trust & Scoring Platform.

## Tech Stack Recommendations

> [!TIP]
> Given the "AI-Powered" nature of the platform, a Python-based stack is recommended for seamless integration with AI/ML models and libraries.

- **Backend Framework**: FastAPI (High performance, async support, built-in Swagger)
- **Database**: MySQL (Relational integrity)
- **ORM**: SQLAlchemy (using `pymysql` or `mysqlclient`)
- **AI Integration**: OpenAI SDK / LangChain / HuggingFace
- **Cache**: Redis (For score caching and rate limiting)
- **Authentication**: JWT (JSON Web Tokens)
- **Documentation**: Swagger/OpenAPI (Built into FastAPI)
- **Deployment**: Docker + AWS/GCP

## Proposed Project Structure

This structure maps to the **FastAPI** framework and ensures separation of concerns.

```text
/
├── app/
│   ├── api/                # [API Layer] Controller/Route handlers
│   │   ├── v1/
│   │   │   ├── auth.py     # Login/Register
│   │   │   ├── users.py    # User records
│   │   │   ├── entities.py # Business entities
│   │   │   └── scoring.py  # Score endpoints
│   ├── core/               # [Global] Settings, Security (JWT), Exceptions
│   ├── db/                 # [Data Layer] Session management & Models
│   ├── services/           # [Logic Layer] Business logic & AI algorithms
│   ├── schemas/            # [Validation Layer] Pydantic models (Data Transfer Objects)
│   ├── utils/              # [Support] Logger, Date helpers
│   └── main.py             # Entry point
├── tests/                  # Automated tests
├── Dockerfile              # Containerization
└── requirements.txt        # Dependencies
```

## Database Schema & ER Diagram

The following ER diagram illustrates the core entities and their relationships within the Trust & Scoring Platform.

```mermaid
erDiagram
    USER ||--o{ AUDIT_LOG : "triggers"
    ENTITY ||--o{ SCORE : "has"
    ENTITY ||--o{ SCORE_HISTORY : "tracks"
    SCORE ||--o{ SCORE_HISTORY : "snapshot_of"
    
    USER {
        int id PK
        string username
        string hashed_password
        string role "Admin | Analyst | Client"
        datetime created_at
    }

    ENTITY {
        int id PK
        string name
        string type "Company | Person | Asset"
        string status "Active | Pending | Archived"
        datetime created_at
    }

    SCORE {
        int id PK
        int entity_id FK
        float total_value
        string category "Low | Medium | High"
        int version
        datetime calculated_at
    }

    SCORING_RULE {
        int id PK
        string name
        float weight
        string criteria_type
        float threshold
    }

    SCORE_HISTORY {
        int id PK
        int entity_id FK
        int score_id FK
        string change_reason
        datetime changed_at
    }

    AUDIT_LOG {
        int id PK
        int user_id FK
        string action
        string entity_description
        datetime timestamp
    }
```

## Phase-wise Breakdown

### Phase 1: Core API & Auth (Days 1–10)
- **Focus**: Setting up the "Skeleton" of the application.
- **Key Deliverable**: A functional API with user registration, login, and JWT-based role-based access.

### Phase 2: Database & Entity Logic (Days 11–20)
- **Focus**: Data persistence and entity management.
- **Key Deliverable**: ER Diagram and robust ORM models with audit trailing (history tracking).

### Phase 3: Scoring Engine (Days 21–30)
- **Focus**: The core "Trust" logic.
- **Key Deliverable**: A rule-based algorithm that calculates scores based on configurable weights.

### Phase 4: AI Service Integration (Days 31–40)
- **Focus**: Augmenting the engine with AI insights.
- **Key Deliverable**: AI-assisted risk reasoning and explainable score outputs.

### Phase 5: Security, Cloud & Scale (Days 41–50)
- **Focus**: Production readiness.
- **Key Deliverable**: Dockerized application ready for cloud deployment with monitoring.

## System Architecture

The following diagram illustrates how the components of the project structure interact.

```mermaid
graph TD
    Client[Client Browser/Postman] -->|HTTP/JWT| API[FastAPI Layer]
    subgraph "Backend - app/"
        API -->|Validates| UI[schemas/]
        API -->|Calls| Logic[services/scoring_engine.py]
        Logic -->|Calculates| Calc[Scoring Engine]
        Calc -->|Reads/Writes| DB[(MySQL)]
        Logic -->|Asks| AI[services/ai_service.py]
        AI -->|Requests| OpenAI[OpenAI API]
    end
    subgraph "Data Layer"
        DB --- Models[db/models.py]
    end
```

## MVP Scope (Minimum Viable Product)

The MVP will be completed by **Day 30** (End of Phase 3) and will include:
1. **Secure Auth**: User registration and login with JWT.
2. **Entity Management**: CRUD operations for entities (companies/people).
3. **Core Scoring**: A rule-based scoring engine that provides a "Trust Score" (Low/Medium/High).
4. **Auditability**: History tracking of every score change.

> [!NOTE]
> AI Integration and Cloud Scale (Phases 4 & 5) are considered "v1.0" features, following the MVP.

## Verification Plan

### Automated Tests
- `pytest` for unit tests of the scoring engine.
- API integration tests for authentication and entity onboarding.

### Manual Verification
- Testing API endpoints via Swagger UI (`/docs`).
- Verifying database updates via a DB client.
