# 🤖 ChatBot – Enterprise AI Assistant Monorepo
### Google Agent Development Kit (ADK) & Next.js 16 Full-Stack Platform

An enterprise-grade, end-to-end AI assistant platform featuring **Multi-Agent Orchestration** via **Google Agent Development Kit (ADK)**, **Role-Based Access Control (RBAC)**, **3-Way Switchable Vector Databases** (PostgreSQL `pgvector`, ChromaDB, FAISS), **Dual LLM Providers** (Google Gemini & Groq LLaMA-3), and a modern, responsive **Next.js 16 (React 19)** frontend with Dark/Night mode.

---

## 📑 Table of Contents

- [System Working Flow & Architecture](#-system-working-flow--architecture)
  - [1. High-Level System Architecture](#1-high-level-system-architecture)
  - [2. Multi-Agent RAG Execution Flow](#2-multi-agent-rag-execution-flow)
  - [3. Document Ingestion & Auto-Indexing Flow](#3-document-ingestion--auto-indexing-flow)
  - [4. Authentication & RBAC Authorization Flow](#4-authentication--rbac-authorization-flow)
- [Monorepo Project Structure](#-monorepo-project-structure)
  - [Full Monorepo Tree](#full-monorepo-tree)
  - [Frontend Architecture (`frontend/`)](#frontend-architecture-frontend)
  - [Backend Architecture (`adk-backend/`)](#backend-architecture-adk-backend)
- [Role-Based Access Control (RBAC) Matrix](#-role-based-access-control-rbac-matrix)
- [3-Way Switchable Vector Databases](#-3-way-switchable-vector-databases)
- [Dual LLM Engine: Google Gemini & Groq LLaMA-3](#-dual-llm-engine-google-gemini--groq-llama-3)
- [Redis Rate Limiting & Denial of Service Protection](#-redis-rate-limiting--denial-of-service-protection)
- [Enterprise Observability: Logging, Metrics & Tracing](#-enterprise-observability-logging-metrics--tracing)
- [Local Setup & Getting Started](#-local-setup--getting-started)
- [Interactive Swagger UI & API Endpoints](#-interactive-swagger-ui--api-endpoints)
- [Pre-Seeded Demo Accounts](#-pre-seeded-demo-accounts)
- [Environment Configuration Guide](#-environment-configuration-guide)

---

## 🏗️ System Working Flow & Architecture

### 1. High-Level System Architecture

The following diagram illustrates how the client layer, FastAPI gateway, Google ADK multi-agent layer, vector databases, and LLM inference providers communicate:

```mermaid
flowchart TD
    subgraph ClientLayer ["1. Client Layer (Next.js 16 + React 19)"]
        User(["User / Employee"])
        WebUI["Interactive Web App (Port 3000)"]
        NavbarComp["Navbar & Live Health Heartbeat"]
        ChatComp["ChatInterface (Streaming UI & Citations)"]
        AuthComp["AuthModal (JWT & One-Click Demo Logins)"]
        UploadComp["DocumentUploadModal (Auto-Index)"]
        VectorComp["VectorDbModal (3-Way Engine Switcher)"]
        APIClient["Frontend API Client (lib/api.ts)"]
        
        User --> WebUI
        WebUI --> NavbarComp
        WebUI --> ChatComp
        WebUI --> AuthComp
        WebUI --> UploadComp
        WebUI --> VectorComp
        ChatComp --> APIClient
        AuthComp --> APIClient
        UploadComp --> APIClient
        VectorComp --> APIClient
    end

    subgraph APIGateway ["2. Gateway & Security (FastAPI)"]
        EndpointRouter["FastAPI Application (Port 8000)"]
        JWTHandler["PyJWT Token Validator (OAuth2 Bearer)"]
        RBACGuard["RBAC Scope Permission Guard (deps.py)"]
        
        APIClient --> |"HTTP / REST JSON"| EndpointRouter
        EndpointRouter --> JWTHandler
        JWTHandler --> RBACGuard
    end

    subgraph ADKLayer ["3. Google Agent Development Kit (ADK)"]
        ADKService["ADKAgentService (app/services/adk_agent_service.py)"]
        Supervisor["itcellbot_supervisor (Root Coordinator)"]
        
        subgraph AgentsList ["Specialized Department Agents"]
            FinanceAgent["finance_agent (Financial Reports & Budgets)"]
            HRAgent["hr_agent (Payroll, Directory, Leave)"]
            EngAgent["engineering_agent (Architecture & DevOps)"]
            MktAgent["marketing_agent (Campaigns & Performance)"]
            GenAgent["general_agent (Employee Handbook & Policies)"]
        end

        ADKTools["ADK Function Tools (tools.py)"]
        ADKRunner["Google ADK Runner & InMemorySessionService"]

        RBACGuard --> ADKService
        ADKService --> Supervisor
        Supervisor --> |"Route by Department"| FinanceAgent
        Supervisor --> |"Route by Department"| HRAgent
        Supervisor --> |"Route by Department"| EngAgent
        Supervisor --> |"Route by Department"| MktAgent
        Supervisor --> |"Route by Department"| GenAgent
        
        AgentsList --> ADKTools
        AgentsList --> ADKRunner
    end

    subgraph DataStorage ["4. Knowledge Stores & Databases"]
        UserStore[("User Database (PostgreSQL / JSON Fallback)")]
        
        subgraph VectorEngines ["3-Way Switchable Vector Engines"]
            PGVectorStore[("PostgreSQL pgvector (Primary)")]
            ChromaStore[("ChromaDB Collections (Secondary)")]
            FAISSStore[("FAISS Embeddings (Tertiary)")]
        end

        JWTHandler --> UserStore
        ADKTools --> VectorEngines
    end

    subgraph ModelEngines ["5. Dual LLM Inference Providers"]
        GeminiEngine["Google Gemini (gemini-2.5-flash-lite)"]
        GroqEngine["Groq LLaMA-3 (llama3-8b-8192 via GroqLlm Adapter)"]
        OfflineFallback["Intelligent Grounded Offline Fallback"]

        ADKRunner --> GeminiEngine
        ADKRunner --> GroqEngine
        ADKRunner --> OfflineFallback
    end

    ModelEngines --> ADKRunner
    ADKRunner --> ADKService
    ADKService --> EndpointRouter
    EndpointRouter --> APIClient
    APIClient --> ChatComp
```

---

### 2. Multi-Agent RAG Execution Flow

When a user submits a query via the chat interface, the query flows through the multi-agent pipeline with role validation, vector retrieval, and LLM grounding:

```mermaid
sequenceDiagram
    autonumber
    actor User as Employee / User
    participant Frontend as Next.js 16 Web UI
    participant API as FastAPI Gateway
    participant ADK as Google ADK Agent Service
    participant Agent as Specialized Department Agent
    participant VectorDB as Active Vector Store (PG/Chroma/FAISS)
    participant LLM as Gemini / Groq LLM

    User->>Frontend: Types question & selects Role (e.g., "finance")
    Frontend->>API: POST /rag_chat {"query": "...", "role": "finance", "top_k": 10}
    API->>API: Validate JWT Bearer token & verify user role
    
    API->>VectorDB: Query embeddings (SentenceTransformers 384-d)
    VectorDB-->>API: Return top-k semantic matches + similarity scores

    alt No relevant documents in role scope
        API-->>Frontend: "Access denied. This information is restricted outside your finance access."
        Frontend-->>User: Display role boundary restriction notice
    else Relevant document context found
        API->>ADK: Dispatch to Google ADK Agent Service
        ADK->>Agent: Select finance_agent with role instructions
        Agent->>Agent: Verify scope & format prompt with conversation history
        
        alt Live API Key Available (Gemini or Groq)
            Agent->>LLM: Stream inference with grounded context
            LLM-->>Agent: Grounded, factual response
        else Offline Mode (No API Key)
            Agent->>Agent: Extract grounded factual synthesis directly from context
        end

        Agent->>ADK: Yield completion events & tool execution metadata
        ADK->>API: Record turn in conversation memory & ADK session
        API-->>Frontend: ChatResponse {response, role, sources, latency_ms, adk_agent, model}
        Frontend-->>User: Render markdown reply with collapsible citations & latency badge
    end
```

---

### 3. Document Ingestion & Auto-Indexing Flow

When a department user or administrator uploads a new document (`.md`, `.txt`, `.csv`):

```mermaid
flowchart LR
    UploadDoc(["Document Upload (.md, .txt, .csv)"]) --> RBACCheck{"User Role Allowed for Target Dept?"}
    
    RBACCheck --> |"No"| DenyUpload["403 Forbidden Error"]
    RBACCheck --> |"Yes"| SaveFile["Save to resources/data/{role}/"]
    
    SaveFile --> ParseDoc["Parse Document (Markdown / CSV DictReader)"]
    ParseDoc --> Chunking["Recursive Splitter (chunk_size: 500, overlap: 50)"]
    Chunking --> Embeddings["SentenceTransformers (all-MiniLM-L6-v2)"]
    
    Embeddings --> SyncStores["Synchronize All 3 Vector Stores"]
    SyncStores --> PG["PostgreSQL (document_chunks table)"]
    SyncStores --> Chroma["ChromaDB (chroma_db/ collection)"]
    SyncStores --> FAISS["FAISS (faiss_vectors/ npz + json)"]
    
    SyncStores --> Done(["201 Created: Auto-Indexed Response"])
```

---

### 4. Authentication & RBAC Authorization Flow

```mermaid
flowchart TD
    UserAction(["User Submits Login / Demo Account"]) --> LoginEndpoint["POST /login"]
    LoginEndpoint --> ValidateCreds{"Verify Password (Bcrypt)"}
    
    ValidateCreds --> |"Invalid"| Err401["401 Unauthorized"]
    ValidateCreds --> |"Valid"| IssueToken["Issue PyJWT Access Token (exp: 60m)"]
    
    IssueToken --> StoreClient["Save Token in Browser localStorage"]
    StoreClient --> APIReq["Next Request with 'Authorization: Bearer <token>'"]
    
    APIReq --> DecodeToken["Decode Token & Validate Signature"]
    DecodeToken --> CheckRole{"Does user role match endpoint requirement?"}
    
    CheckRole --> |"c-suite"| AllowAll["Universal Access Allowed"]
    CheckRole --> |"Department Match"| AllowDept["Department Access Allowed"]
    CheckRole --> |"Scope Mismatch"| Deny403["403 Forbidden"]
```

---

## 🗂️ Monorepo Project Structure

### Full Monorepo Tree

```
adk-chatbot-agent/
├── frontend/                               # Next.js 16 App Router Frontend
│   ├── app/
│   │   ├── globals.css                     # Global styles, Tailwind base, and radiant gradient mesh
│   │   ├── layout.tsx                      # Root HTML layout with ThemeProvider and font setup
│   │   ├── page.tsx                        # Main page composing Navbar and ChatInterface
│   │   └── providers.tsx                   # next-themes ThemeProvider wrapper (Dark/Light/Night)
│   ├── components/
│   │   ├── AuthModal.tsx                   # Login, register, and one-click demo login buttons
│   │   ├── ChatInterface.tsx               # Chat stream, collapsible citations, preset prompt chips
│   │   ├── DocumentUploadModal.tsx         # Department file upload with automatic vector indexing
│   │   ├── Navbar.tsx                      # Brand header, role indicator, live health heartbeat
│   │   ├── RolePermissionsModal.tsx        # Department access permission scope inspector
│   │   ├── ThemeToggle.tsx                 # Sun/Moon/Monitor theme switcher toggle
│   │   └── VectorDbModal.tsx               # 3-Way vector store switcher & collection chunk counts
│   ├── lib/
│   │   └── api.ts                          # Full typed TypeScript client for backend REST endpoints
│   ├── next.config.mjs                     # Next.js production & compilation configuration
│   ├── package.json                        # Dependencies: Next.js 16, React 19, Lucide, Tailwind
│   ├── postcss.config.js                   # PostCSS configuration for Tailwind CSS
│   ├── tailwind.config.js                  # Tailwind tokens, radiant mesh colors, glassmorphism
│   └── tsconfig.json                       # Strict TypeScript compiler options
│
├── adk-backend/                            # Google Agent Development Kit (ADK) FastAPI Backend
│   ├── app/
│   │   ├── main.py                         # FastAPI factory, OpenAPI docs, CORS, router mounting
│   │   ├── adk/                            # Google ADK Core Layer
│   │   │   ├── __init__.py                 # ADK package init (auto-registers custom models)
│   │   │   ├── agents.py                   # Supervisor & 5 Specialized Department Agents
│   │   │   ├── groq_llm.py                 # Custom Groq LLaMA-3 adapter for Google ADK LLMRegistry
│   │   │   └── tools.py                    # Vector retrieval & RBAC validation function tools
│   │   ├── api/
│   │   │   ├── deps.py                     # PyJWT token decoding and RBAC dependencies
│   │   │   └── v1/
│   │   │       ├── router.py               # Master v1 router aggregating all endpoint modules
│   │   │       └── endpoints/
│   │   │           ├── adk.py              # /adk/agents, /adk/chat (Direct ADK inspection)
│   │   │           ├── auth.py             # /register, /login, /logout, /me, /users
│   │   │           ├── chat.py             # /rag_chat, /history, /clear_history
│   │   │           ├── documents.py        # /documents/upload, /documents, /documents/{role}/{file}
│   │   │           ├── health.py           # /health, /info (Diagnostic heartbeat)
│   │   │           └── vectors.py          # /build_vectors, /vector_status, /switch_db, /roles
│   │   ├── core/
│   │   │   ├── config.py                   # Central settings (paths, JWT, Gemini, Groq, roles)
│   │   │   ├── database.py                 # User repository (PostgreSQL with JSON fallback)
│   │   │   ├── postgres.py                 # PostgreSQL connection pool & socket management
│   │   │   └── security.py                 # Bcrypt hashing, PyJWT token issuance, OAuth2 scheme
│   │   ├── schemas/                        # Pydantic Request & Response Models
│   │   │   ├── adk.py                      # ADK Agent and direct chat schemas
│   │   │   ├── auth.py                     # Auth, registration, and token schemas
│   │   │   ├── chat.py                     # ChatRequest, ChatResponse, DocumentSource schemas
│   │   │   ├── common.py                   # HealthResponse, SystemInfoResponse schemas
│   │   │   ├── document.py                 # DocumentUploadResponse, DocumentItem schemas
│   │   │   └── vector.py                   # BuildVectorsResponse, VectorStoreStatusResponse
│   │   └── services/
│   │       ├── adk_agent_service.py        # Google ADK Runner & multi-turn session orchestrator
│   │       ├── auth_service.py             # User registration, authentication, status
│   │       ├── document_loader.py          # Markdown, CSV, Text loader & recursive chunker
│   │       ├── llm_service.py              # Multi-provider LLM caller (Groq LLaMA-3 / Gemini)
│   │       ├── memory_service.py           # Multi-turn conversation memory per user/role
│   │       ├── rag_service.py              # RAG pipeline orchestrator delegating to Google ADK
│   │       └── vector_service.py           # 3-way vector engine (Postgres pgvector, Chroma, FAISS)
│   ├── chroma_db/                          # ChromaDB collection files & SQLite storage
│   ├── faiss_vectors/                      # FAISS compressed vector files (vectors.npz + docs.json)
│   ├── resources/data/                     # Department markdown & CSV knowledge documents
│   │   ├── engineering/                    # Engineering blueprints & DevOps documentation
│   │   ├── finance/                        # Quarterly reports, financial summaries, balance sheets
│   │   ├── general/                        # General company handbook & onboarding policies
│   │   ├── hr/                             # Employee attendance, leave, payroll CSV data
│   │   └── marketing/                      # Marketing campaigns & Q1-Q4 market performance reports
│   ├── data/
│   │   └── users.json                      # Seeded users database with bcrypt password hashes
│   ├── .env.example                        # Backend environment variable template
│   ├── .env                                # Active backend environment configuration
│   ├── requirements.txt                    # Dependencies (google-adk, google-genai, fastapi, etc.)
│   ├── run.py                              # Server launch script (`python run.py`)
│   ├── main.py                             # ASGI application entrypoint
│   └── README.md                           # Backend-specific documentation
│
├── .env.example                            # Root workspace environment template
├── .gitignore                              # Monorepo git ignore rules
└── README.md                               # This documentation
```

---

### Frontend Architecture (`frontend/`)

```mermaid
flowchart TD
    subgraph FrontendComponents ["Frontend Component Tree"]
        Layout["app/layout.tsx"]
        Providers["app/providers.tsx (next-themes)"]
        Page["app/page.tsx"]
        Navbar["components/Navbar.tsx"]
        ChatInterface["components/ChatInterface.tsx"]
        ThemeToggle["components/ThemeToggle.tsx"]
        AuthModal["components/AuthModal.tsx"]
        UploadModal["components/DocumentUploadModal.tsx"]
        VectorModal["components/VectorDbModal.tsx"]
        RoleModal["components/RolePermissionsModal.tsx"]
        API["lib/api.ts (Fetch API Client)"]

        Layout --> Providers
        Providers --> Page
        Page --> Navbar
        Page --> ChatInterface
        Navbar --> ThemeToggle
        Navbar --> AuthModal
        Navbar --> UploadModal
        Navbar --> VectorModal
        Navbar --> RoleModal
        
        ChatInterface --> API
        AuthModal --> API
        UploadModal --> API
        VectorModal --> API
        Navbar --> API
    end
```

---

### Backend Architecture (`adk-backend/`)

```mermaid
flowchart TD
    subgraph BackendLayers ["Backend Modular Layers"]
        Main["app/main.py (FastAPI Application)"]
        Router["api/v1/router.py"]
        
        subgraph Endpoints ["API Endpoints"]
            EP_ADK["api/v1/endpoints/adk.py"]
            EP_Auth["api/v1/endpoints/auth.py"]
            EP_Chat["api/v1/endpoints/chat.py"]
            EP_Docs["api/v1/endpoints/documents.py"]
            EP_Vectors["api/v1/endpoints/vectors.py"]
            EP_Health["api/v1/endpoints/health.py"]
        end

        subgraph Services ["Service Orchestration"]
            ADKService["services/adk_agent_service.py"]
            VectorService["services/vector_service.py"]
            LLMService["services/llm_service.py"]
            AuthService["services/auth_service.py"]
            DocLoader["services/document_loader.py"]
            MemoryService["services/memory_service.py"]
        end

        subgraph ADKCore ["Google ADK Core"]
            Agents["adk/agents.py (Supervisor & Sub-Agents)"]
            Tools["adk/tools.py (Retrieval & RBAC Tools)"]
            GroqAdapter["adk/groq_llm.py (BaseLlm Adapter)"]
        end

        subgraph CoreInfra ["Core Infrastructure"]
            Config["core/config.py (Pydantic Settings)"]
            Security["core/security.py (Bcrypt & PyJWT)"]
            Database["core/database.py (Master User Repository)"]
            Postgres["core/postgres.py (Connection Pool & Sockets)"]
        end

        Main --> Router
        Router --> Endpoints
        Endpoints --> Services
        Services --> ADKCore
        Services --> CoreInfra
        ADKCore --> CoreInfra
    end
```

---

## 🔐 Role-Based Access Control (RBAC) Matrix

Every query and document action is checked against the user's authenticated department role:

| Role | Permitted Departments | Scope Description | Refusal Policy on Out-of-Scope Queries |
|---|---|---|---|
| **`c-suite`** | `engineering`, `finance`, `hr`, `marketing`, `general` | Universal unrestricted cross-department access | Universal clearance; no refusals |
| **`finance`** | `finance` + `general` | Budgets, revenue, balance sheets, financial reports | Refuses Engineering, HR, Marketing queries |
| **`hr`** | `hr` + `general` | Employee records, attendance, payroll, leave balance | Refuses Engineering, Finance, Marketing queries |
| **`engineering`** | `engineering` + `general` | Architecture blueprints, DevOps, CI/CD, microservices | Refuses Finance, HR, Marketing queries |
| **`marketing`** | `marketing` + `general` | Campaigns, customer metrics, quarterly market reports | Refuses Finance, HR, Engineering queries |
| **`employee`** | `general` | Company handbook, leave policies, benefits | Refuses all department-specific internal records |

> [!IMPORTANT]
> If a user attempts to ask questions outside their role scope, the Google ADK Agent intercepts the retrieval and replies:
> *"Access denied. This information is restricted outside your {role} access."*

---

## 🗄️ 3-Way Switchable Vector Databases

The system abstracts vector indexing and semantic similarity search across three production-ready backends:

```mermaid
flowchart TD
    VectorService["VectorService (app/services/vector_service.py)"]
    
    VectorService --> |"VECTOR_DB_TYPE=postgres"| PGStore["PGVectorStore"]
    VectorService --> |"VECTOR_DB_TYPE=chromadb"| ChromaStore["ChromaVectorStore"]
    VectorService --> |"VECTOR_DB_TYPE=faiss"| FAISSStore["FAISSVectorStore"]
    
    PGStore --> PGDB[("PostgreSQL document_chunks table\nHNSW Cosine Index (384-d)")]
    ChromaStore --> SQLiteDB[("chroma_db/chroma.sqlite3\nPersistent Chroma Collections")]
    FAISSStore --> DiskFiles[("faiss_vectors/{role}/\nvectors.npz + documents.json")]
```

- **Switching via `.env`**: Set `VECTOR_DB_TYPE=postgres`, `chromadb`, or `faiss`.
- **Switching at Runtime**: Use `POST /switch_db?db_type=...` or click the **Vector DB** modal in the frontend Navbar.
- **Index Synchronization**: Calling `POST /build_vectors` embeds documents via `SentenceTransformers` (`all-MiniLM-L6-v2`) and synchronizes all stores simultaneously.

---

## ⚡ Dual LLM Engine: Google Gemini & Groq LLaMA-3

The platform gives you seamless choice between Google's Gemini models and Groq's high-speed LLaMA-3:

```mermaid
flowchart LR
    AgentCall["ADK Agent Invocation"] --> CheckKeys{"Which API Keys are Configured?"}
    
    CheckKeys --> |"GROQ_API_KEY Present"| RunGroq["Groq LLaMA-3 Engine\nModel: llama3-8b-8192\nVia GroqLlm BaseLlm Adapter"]
    CheckKeys --> |"GEMINI_API_KEY Present"| RunGemini["Google GenAI Engine\nModel: gemini-2.5-flash-lite\nNative Google ADK Flow"]
    CheckKeys --> |"No API Key / Offline"| RunOffline["Intelligent Offline Engine\nGrounded factual extraction\nStrict role boundary enforcement"]

    RunGroq --> FormattedOutput["Final Grounded Response with Source Citations"]
    RunGemini --> FormattedOutput
    RunOffline --> FormattedOutput
```

1. **Google Gemini (Google ADK Native)**:
   - Optimized for `gemini-2.5-flash-lite` and `gemini-2.0-flash`.
   - Utilizes `google.genai` SDK and Google ADK's native runner workflows.
2. **Groq LLaMA-3 (High-Speed Inference)**:
   - Configured with `GROQ_MODEL=llama3-8b-8192`.
   - Integrated as a first-class citizen inside Google ADK via `app.adk.groq_llm.GroqLlm`.
3. **Offline Mode**:
   - When no external API keys are configured, the system provides factual answers extracted directly from retrieved context chunks.

---

## 🛡️ Redis Rate Limiting & Denial of Service Protection

The platform features an enterprise **Redis Rate Limiting and Automated IP Banning Middleware** (`RateLimitMiddleware`) with sub-millisecond Sliding Window tracking via Redis Sorted Sets (`ZSET`) and a thread-safe in-memory fallback:

### 1. Rate Limiting Rules & Ban Policies

| Route Scope | Target Endpoints | Rate Limit Threshold | Penalty Action | Ban Duration | HTTP Response |
|---|---|---|---|---|---|
| **Authentication Routes** | `/login`, `/register`, `/logout`, `/me`, `/get_user_status`, `/protected`, `/users` | **3 req / sec** | **Immediate 1-Hour Ban** | **3,600 seconds** (1 hour) | `429 Too Many Requests` + `Retry-After: 3600` |
| **General Routes** | `/rag_chat`, `/history`, `/documents`, `/build_vectors`, `/info`, etc. | **5 req / sec** (Burst) & **250 req / min** (Sustained) | **Immediate 30-Min Ban** | **1,800 seconds** (30 mins) | `429 Too Many Requests` + `Retry-After: 1800` |

### 2. High-Performance Sliding Window Architecture

```mermaid
flowchart TD
    Req(["Incoming Request from IP"]) --> MW["RateLimitMiddleware"]
    MW --> RouteCheck{"Is Auth Route or General Route?"}
    
    RouteCheck --> |"Auth Route"| CheckAuthBan{"Is IP in ban:auth:{ip}?"}
    CheckAuthBan --> |"Yes (Banned)"| BlockAuth["429 Too Many Requests (Retry-After: remaining TTL)"]
    CheckAuthBan --> |"No"| SlidingAuth["Sliding 1.0s Window (ZSET rate:auth:{ip})"]
    SlidingAuth --> OverAuth{"Requests in last 1.0s > 3?"}
    OverAuth --> |"Yes"| BanAuth["Set ban:auth:{ip} TTL=3600s (1 Hour Ban) --> 429 Error"]
    OverAuth --> |"No"| AllowAuth["Process Auth Request (Headers: X-RateLimit-Remaining)"]
    
    RouteCheck --> |"General Route"| CheckGenBan{"Is IP in ban:general:{ip}?"}
    CheckGenBan --> |"Yes (Banned)"| BlockGen["429 Too Many Requests (Retry-After: remaining TTL)"]
    CheckGenBan --> |"No"| SlidingBurst["Check 1.0s Burst (> 5 req/s) & 60.0s Sustained (> 250 req/m)"]
    SlidingBurst --> OverGen{"Exceeded 5/sec or 250/min?"}
    OverGen --> |"Yes"| BanGen["Set ban:general:{ip} TTL=1800s (30 Min Ban) --> 429 Error"]
    OverGen --> |"No"| AllowGen["Process General Request (Headers: X-RateLimit-Remaining)"]
```

### 3. Key Technical Capabilities
- **Exact Sliding Window Tracking**: Avoids the "boundary burst" loophole of integer-second counters by maintaining high-precision epoch timestamps in Redis Sorted Sets (`ZSET`).
- **Resilient In-Memory Fallback**: If Redis is offline or undergoing maintenance, the service seamlessly falls back to a thread-safe in-memory store without failing incoming user requests.
- **RFC-Standard HTTP Headers**: Injects `Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Banned` on every request.
- **Prometheus Telemetry**: Emits `rate_limit_exceeded_total`, `rate_limit_bans_total`, and `rate_limit_banned_requests_total` directly into Prometheus `/metrics`.
- **Administrative Management Endpoints**:
  - `GET /rate_limit/status`: View active IP bans, remaining TTLs, rules, and backend storage mode.
  - `POST /rate_limit/unban`: Unban an IP address on demand (`{"ip": "192.168.1.101"}`).
  - `POST /rate_limit/reset`: Clear all window counters and bans for testing.

---

---

## 📊 Enterprise Observability: Logging, Metrics & Tracing

The platform implements the **Three Pillars of Observability** designed for mission-critical enterprise AI deployments:

```mermaid
flowchart TD
    Req(["Incoming Client Request"]) --> ObsMW["ObservabilityMiddleware"]
    
    subgraph ObservabilityCore ["Enterprise Observability Suite"]
        subgraph TracingPillar ["1. Distributed Tracing (OpenTelemetry)"]
            RootSpan["Root HTTP Span (X-Trace-ID, X-Request-ID)"]
            AuthSpan["auth.validate_jwt"]
            RBACSpan["rbac.verify_scope"]
            VectorSpan["vector.similarity_search (HNSW / Chroma / FAISS)"]
            ADKSpan["adk.agent.{department_agent}"]
            LLMSpan["llm.inference (Gemini / Groq LLaMA-3)"]
            
            RootSpan --> AuthSpan --> RBACSpan --> VectorSpan --> ADKSpan --> LLMSpan
        end

        subgraph MetricsPillar ["2. Real-Time Prometheus Metrics (/metrics)"]
            HTTPCounters["http_requests_total & http_request_duration_seconds"]
            AgentCounters["adk_agent_executions_total (partitioned by dept role)"]
            RBACCounters["rbac_decisions_total (ALLOWED vs DENIED)"]
            VectorCounters["vector_searches_total & vector_search_duration_seconds"]
            SystemGauges["process_cpu_percent & process_resident_memory_bytes (psutil)"]
        end

        subgraph LoggingPillar ["3. Contextual Structured Logging"]
            JSONFormat["Structured JSON Formatter & Colored Console"]
            ContextVars["Correlation Context (trace_id, span_id, request_id, role, user)"]
            LogRingBuffer["In-Memory Circular Buffer (1,000 recent events)"]
        end
    end

    ObsMW --> TracingPillar
    ObsMW --> MetricsPillar
    ObsMW --> LoggingPillar
    
    ObservabilityCore --> FrontendDashboard["Next.js Observability Modal & Waterfall UI"]
```

### 1. Distributed Tracing (OpenTelemetry)
- **Automatic Trace & Span Hierarchy**: Generates and correlates W3C TraceContext and `X-Trace-ID` headers across all asynchronous requests.
- **Waterfall Visualization**: View execution breakdown from the FastAPI Gateway through Vector Similarity Search, Google ADK Supervisor routing, and LLM inference.
- **Trace Inspection Endpoints**:
  - `GET /observability/traces`: List recent requests with durations and status codes.
  - `GET /observability/traces/{trace_id}`: Inspect full hierarchical span trees.

### 2. Prometheus Metrics (`/metrics`)
- **Prometheus Text Format**: Emits standard text exposition format directly at `/metrics` for scraping by Prometheus, Grafana Alloy, Datadog, or AWS CloudWatch.
- **Tracked Telemetry**:
  - `http_requests_total`: Labeled by `method`, `endpoint`, and `status`.
  - `http_request_duration_seconds`: Histogram with standard latency buckets.
  - `adk_agent_executions_total`: Labeled by `agent` and `role`.
  - `rbac_decisions_total`: Labeled by `role`, `target_department`, and `decision` (`ALLOWED` vs `DENIED`).
  - `vector_searches_total`: Labeled by `db_type` and `role`.
  - `process_cpu_percent` & `process_resident_memory_bytes`: Real-time system gauges via `psutil`.

### 3. Contextual Structured Logging
- **Correlation IDs**: Every log record automatically injects the active `trace_id`, `span_id`, `request_id`, `user`, and `role`.
- **Searchable Audit Stream**: Query in-memory logs via `GET /observability/logs` with level filtering (`INFO`, `WARNING`, `ERROR`) and keyword search.

---

## 🚀 Local Setup & Getting Started

### ⚡ One-Go Launch with Docker Compose (Recommended)

Launch the entire stack — **PostgreSQL (pgvector)**, **Redis (Rate Limiter)**, **Google ADK FastAPI Backend**, and **Next.js 16 Frontend** — with a single command:

```bash
# 1. Clone or navigate to the workspace
cd /home/summit/Music/adk-chatbot-agent

# 2. (Optional) Configure API keys in adk-backend/.env
cp .env.example adk-backend/.env

# 3. Launch the full platform in one go
docker compose up -d --build
```

#### Health-Checked Startup Sequence
Docker Compose enforces strict dependency health checks:
1. `postgres` (pgvector 16) starts and reaches healthy status (`pg_isready`).
2. `redis` (v7 Alpine) starts and reaches healthy status (`redis-cli ping`).
3. `backend` starts only after `postgres` and `redis` are healthy, initializes DB tables, seeds accounts, and verifies `/health`.
4. `frontend` starts only after `backend` is healthy and listening on port 8000.

#### Useful Docker Commands
```bash
# View real-time aggregated logs across all 4 services
docker compose logs -f

# Check health and container status
docker compose ps

# Graceful shutdown (preserves all user info and vector volumes)
docker compose down

# Full reset (erases persistent volumes)
docker compose down -v
```

* **Frontend Web UI**: [http://localhost:3000](http://localhost:3000)
* **Backend API & Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **Prometheus Telemetry**: [http://localhost:8000/metrics](http://localhost:8000/metrics)
* **PostgreSQL pgvector**: `localhost:5432` (`postgres` / `password`)
* **Redis**: `localhost:6379`

---

### 💻 Manual Local Setup (Without Docker)

### Prerequisites
- **Python**: 3.10+ (Python 3.12 recommended)
- **Node.js**: 18.x or 20.x+
- **npm** or **yarn**

---

### Step 1: Configure Environment

```bash
# Clone or navigate to the workspace
cd /home/summit/Music/adk-chatbot-agent

# Copy environment variables for backend
cp .env.example adk-backend/.env
```

Edit `adk-backend/.env` with your API credentials:
```env
# Google Gemini / ADK Configuration
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite

# Groq LLaMA-3 Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama3-8b-8192

# Vector Store (chromadb, faiss, or postgres)
VECTOR_DB_TYPE=chromadb
```

---

### Step 2: Start the Google ADK Backend

```bash
cd /home/summit/Music/adk-chatbot-agent/adk-backend

# Install Python dependencies
pip install -r requirements.txt

# Start backend server
python run.py
```

* **Backend URL**: [http://localhost:8000](http://localhost:8000)
* **Interactive Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **ReDoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
* **OpenAPI JSON**: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)

---

### Step 3: Start the Next.js Frontend

In a separate terminal:

```bash
cd /home/summit/Music/adk-chatbot-agent/frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

* **Frontend Application**: [http://localhost:3000](http://localhost:3000)

---

## 📋 Interactive Swagger UI & API Endpoints

All endpoints are available both under `/api/v1/...` and directly at root `/...` for backward compatibility.

### 🤖 Google Agent Development Kit (ADK)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/adk/agents` | Inspect all configured ADK agents, models, tools, and sub-agents |
| `POST` | `/adk/chat` | Direct ADK agent chat invocation with session tracking |

### 🔐 Authentication & RBAC
| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/login` | Authenticate & obtain JWT access token | `username`, `password` (Form or JSON) |
| `POST` | `/register` | Register new user account with assigned role | `username`, `password`, `role` |
| `POST` | `/logout` | Invalidate user session | `username` |
| `GET` | `/me` | Get profile of authenticated user | *(Bearer Token)* |
| `GET` | `/get_user_status` | Check if a user is logged in and their role | `?username=...` |
| `GET` | `/protected` | Test token verification and role inspection | *(Bearer Token)* |
| `GET` | `/users` | List all registered users (C-Suite only) | *(Bearer Token)* |

### 💬 Chat & RAG
| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/rag_chat` | Submit question to Google ADK Agent | `{"query": "...", "role": "finance", "top_k": 10}` |
| `GET` | `/history` | Fetch recent multi-turn conversation memory | `?role=finance` |
| `POST` | `/clear_history` | Reset conversation memory for a role | `?role=finance` |

### 📁 Knowledge Base & Vectors
| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/build_vectors` | Ingest and embed department documents | `{"roles": ["finance"], "reset": true, "db_type": "chromadb"}` |
| `GET` | `/vector_status` | Inspect chunk counts and readiness | None |
| `POST` | `/switch_db` | Switch vector store between postgres, chromadb, faiss | `?db_type=chromadb` |
| `GET` | `/roles` | View role-to-data access permission mapping | None |

### 📄 Document Management & Upload
| Method | Endpoint | Description | Request Form / Params |
|---|---|---|---|
| `POST` | `/documents/upload` | Upload & index file (`.md`, `.txt`, `.csv`) into role KB | Form: `file`, `role`, `auto_index` (Bearer Auth) |
| `GET` | `/documents` | List uploaded documents filtered by role | Query: `role` (optional, Bearer Auth) |
| `DELETE` | `/documents/{role}/{filename}` | Delete document and re-index role vectors | Path: `role`, `filename` (Bearer Auth) |

### 🛡️ Rate Limiting & Protection
| Method | Endpoint | Description | Request Body / Params |
|---|---|---|---|
| `GET` | `/rate_limit/status` | View Redis rate limiting status, rules, and active IP bans | None |
| `POST` | `/rate_limit/unban` | Manually unban an IP address | `{"ip": "192.168.1.101"}` |
| `POST` | `/rate_limit/reset` | Clear all active rate limit window counters and bans | None |

### 🏥 Health & System Diagnostics
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Heartbeat health check |
| `GET` | `/info` | Runtime system info, active models (Gemini & Groq), vector DB, and paths |

### 📊 Observability, Metrics & Distributed Tracing
| Method | Endpoint | Description | Query / Form Params |
|---|---|---|---|
| `GET` | `/metrics` | Prometheus standard text exposition metrics | None |
| `GET` | `/observability/metrics` | Real-time JSON telemetry (requests, avg latency, error rate, ADK turns, RBAC decisions, CPU, RAM) | None |
| `GET` | `/observability/traces` | Recent distributed traces list | `limit`, `min_duration_ms`, `has_error` |
| `GET` | `/observability/traces/{trace_id}` | Detailed trace waterfall span tree and metadata | Path: `trace_id` |
| `GET` | `/observability/logs` | Structured logs stream with correlation IDs | `limit`, `level`, `trace_id`, `search` |
| `POST` | `/observability/clear` | Clear in-memory trace waterfall history and log buffers | None |

---

## 👥 Pre-Seeded Demo Accounts

The system includes pre-seeded demo accounts with bcrypt password hashes ready to use in Swagger UI and the Frontend:

| Username | Password | Role | Permitted Access Scope |
|---|---|---|---|
| `admin` | `password123` | `c-suite` | Full universal access across all departments |
| `finance_user` | `password123` | `finance` | Financial statements, reports, and company handbook |
| `hr_user` | `password123` | `hr` | Employee directory, attendance, payroll, handbook |
| `eng_user` | `password123` | `engineering` | Architecture blueprints, DevOps docs, handbook |
| `mkt_user` | `password123` | `marketing` | Marketing campaigns (Q1–Q4 reports), handbook |
| `emp_user` | `password123` | `employee` | General employee handbook & policies |

---

## ⚙️ Environment Configuration Guide

### Backend Environment (`adk-backend/.env`)

```env
# --------------------------------------------------------
# 🧠 Google Agent Development Kit (ADK) & Gemini
# --------------------------------------------------------
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
ADK_APP_NAME=itcellbot_adk

# --------------------------------------------------------
# ⚡ Groq LLM Configuration (LLaMA-3 Inference)
# --------------------------------------------------------
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama3-8b-8192

# --------------------------------------------------------
# 🗄️ Vector Database Selection (postgres | chromadb | faiss)
# --------------------------------------------------------
VECTOR_DB_TYPE=chromadb

CHROMA_PERSIST_DIRECTORY=chroma_db
FAISS_PERSIST_DIRECTORY=faiss_vectors
DATA_DIR=resources/data

# --------------------------------------------------------
# 🔐 PostgreSQL & User Storage Configuration
# --------------------------------------------------------
USER_DB_TYPE=postgres
DB_FILE=data/users.json
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password

# --------------------------------------------------------
# 🔐 JWT Authentication & Security
# --------------------------------------------------------
SECRET_KEY=supersecretkey_chatbot_enterprise_rbac_2026
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# --------------------------------------------------------
# 🌐 Server Settings
# --------------------------------------------------------
HOST=0.0.0.0
PORT=8000
```

### Frontend Environment (`frontend/.env.local`)

```env
# FastAPI Backend URL
NEXT_PUBLIC_API_URL=http://localhost:8000
```
