# 🚀 ChatBot Google Agent Development Kit (ADK) FastAPI Backend & Swagger API

A modular, enterprise-grade **FastAPI** backend rebuilt with **Google's Agent Development Kit (ADK)**, featuring **Multi-Agent Orchestration**, **Role-Based Access Control (RBAC)**, **PostgreSQL & JWT Authentication**, **Department Document Uploading**, and **Retrieval-Augmented Generation (RAG)** with switchable 3-way vector databases (**PostgreSQL pgvector as Primary**, **ChromaDB as Secondary**, **FAISS as Tertiary**).

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Google ADK Architecture](#-google-adk-architecture)
- [Directory Structure](#-directory-structure)
- [3-Way Vector DB Switching (PostgreSQL / ChromaDB / FAISS)](#-3-way-vector-db-switching)
- [PostgreSQL User Storage & Authentication](#-postgresql-user-storage--authentication)
- [Department Document Management & Upload](#-department-document-management--upload)
- [Setup & Running the Server](#-setup--running-the-server)
- [Swagger UI Interactive Guide](#-swagger-ui-interactive-guide)
- [Role-Based Access Control (RBAC)](#-role-based-access-control-rbac)
- [API Endpoints Reference](#-api-endpoints-reference)
- [Pre-Seeded Demo Accounts](#-pre-seeded-demo-accounts)
- [Environment Configuration & Secrets](#-environment-configuration--secrets)

---

## 🌟 Overview

The `adk-backend` adopts **Google's Agent Development Kit (ADK)** to modernize agent creation, tool invocation, conversation session state, and Gemini LLM calling into a clean, code-first architecture:
- **`adk/`**: Dedicated Google ADK agents (`Agent`), supervisor coordinator (`itcellbot_supervisor`), and function tools (`retrieve_department_knowledge`, `verify_role_access`, `list_accessible_departments`).
- **`services/`**: Google ADK agent service (`adk_agent_service.py`), authentication (`auth_service.py`), document loading (`document_loader.py`), switchable vector stores (`vector_service.py`), and memory management (`memory_service.py`).
- **`core/`**: Environment configuration (`config.py`), local PostgreSQL management (`postgres.py`), hybrid user store (`database.py`), and JWT security (`security.py`).
- **`schemas/`**: Pydantic request/response schemas with automatic Swagger UI documentation, validation, and OpenAPI examples.
- **`api/`**: Modular API endpoints organized under `/api/v1/` with root-level backward compatibility aliases.

---

## 🤖 Google ADK Architecture

```mermaid
flowchart TD
    User([User Request]) --> Router[FastAPI Router /rag_chat]
    Router --> ADKService[ADKAgentService]
    ADKService --> Supervisor[itcellbot_supervisor]
    
    Supervisor --> |Delegate by Role| Agents
    subgraph Agents [Google ADK Specialized Agents]
        Finance[finance_agent]
        HR[hr_agent]
        Engineering[engineering_agent]
        Marketing[marketing_agent]
        General[general_agent]
    end

    Agents --> Tools [Google ADK Function Tools]
    Tools --> VectorStore[(Active Vector Store)]
    VectorStore --> |pgvector| Postgres[(PostgreSQL)]
    VectorStore --> |chromadb| Chroma[(ChromaDB)]
    VectorStore --> |faiss| FAISS[(FAISS)]

    Agents --> Runner[Google ADK Runner & SessionService]
    Runner --> Gemini[Google Gemini LLM / Offline Fallback]
```

### Specialized Google ADK Agents
1. **`finance_agent`**: Oversees financial summaries, quarterly reports, budget & expense records.
2. **`hr_agent`**: Oversees employee directory, leave balance, attendance, payroll, and HR records.
3. **`engineering_agent`**: Oversees architecture blueprints, DevOps, CI/CD, and release notes.
4. **`marketing_agent`**: Oversees marketing campaigns, leads, and quarterly market performance reports.
5. **`general_agent`**: Handles general employee handbook, leave policies, onboarding, and benefits.
6. **`itcellbot_supervisor`**: Root coordinator agent with subagents for cross-department orchestration.

---

## 🗂️ Directory Structure

```
adk-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI factory, OpenAPI metadata, CORS, route registration
│   ├── adk/
│   │   ├── __init__.py
│   │   ├── agents.py            # Google ADK Agent definitions & supervisor
│   │   └── tools.py             # Google ADK function tools for retrieval and RBAC
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # Settings (paths, JWT, Google ADK, Gemini, roles, DB switching)
│   │   ├── postgres.py          # PostgreSQL connection pool & socket management
│   │   ├── security.py          # Bcrypt hashing, PyJWT token encoding/decoding, OAuth2
│   │   └── database.py          # Master user database (Postgres table users with JSON fallback)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── adk.py               # Pydantic schemas for ADK agents and direct chat
│   │   ├── auth.py              # Pydantic schemas for Register, Login, Tokens, Users
│   │   ├── chat.py              # Pydantic schemas for ChatRequest, ChatResponse, Sources
│   │   ├── document.py          # Pydantic schemas for DocumentUpload, DocumentItem, Summaries
│   │   ├── vector.py            # Pydantic schemas for BuildVectors, VectorStatus, SwitchDB
│   │   └── common.py            # Health, SystemInfo, and common messages
│   ├── services/
│   │   ├── __init__.py
│   │   ├── adk_agent_service.py # Google ADK Runner & multi-turn session orchestrator
│   │   ├── auth_service.py      # Registration, authentication, user status
│   │   ├── document_loader.py   # Markdown & CSV loaders + Recursive text chunking
│   │   ├── vector_service.py    # PostgreSQL (pgvector), ChromaDB & FAISS vector engines
│   │   ├── memory_service.py    # Multi-turn conversation memory per role/user
│   │   ├── llm_service.py       # Google GenAI / Gemini integration with offline fallback
│   │   └── rag_service.py       # RAG pipeline orchestrator delegating to Google ADK
│   └── api/
│       ├── __init__.py
│       ├── deps.py              # Token validation and role-checking dependencies
│       └── v1/
│           ├── __init__.py
│           ├── router.py        # Master v1 router aggregating all endpoints
│           └── endpoints/
│               ├── __init__.py
│               ├── adk.py       # /adk/agents, /adk/chat
│               ├── auth.py      # /register, /login, /logout, /me, /get_user_status, /users
│               ├── chat.py      # /rag_chat, /history, /clear_history
│               ├── documents.py # /documents/upload, /documents/list, /documents/delete
│               ├── vectors.py   # /build_vectors, /vector_status, /switch_db, /roles
│               └── health.py    # /health, /info
├── chroma_db/                   # Secondary vector database (ChromaDB collections + SQLite storage)
├── faiss_vectors/               # Tertiary vector database (FAISS .npz embeddings + documents.json)
├── resources/data/              # Department markdown and CSV knowledge documents
├── data/
│   └── users.json               # Fallback JSON database of registered users
├── .env.example                 # Environment variables template
├── .env                         # Active environment configuration
├── requirements.txt             # Python package dependencies (including google-adk, google-genai)
├── run.py                       # Launch script (`python run.py`)
├── main.py                      # Root entrypoint (`uvicorn main:app --reload`)
└── README.md                    # This documentation
```

---

## 🗄️ 3-Way Vector DB Switching

The backend features a unified vector storage abstraction supporting three distinct vector databases:
1. **Primary**: **PostgreSQL with `pgvector`** (`document_chunks` table).
2. **Secondary**: **ChromaDB** (`adk-backend/chroma_db/`).
3. **Tertiary**: **FAISS** (`adk-backend/faiss_vectors/`).

### Switching via `.env` file

In `adk-backend/.env`, set `VECTOR_DB_TYPE`:

```env
# Primary: PostgreSQL pgvector
VECTOR_DB_TYPE=postgres

# Secondary: ChromaDB
VECTOR_DB_TYPE=chromadb

# Tertiary: FAISS
VECTOR_DB_TYPE=faiss
```

### Switching via Swagger UI API at Runtime

- `POST /switch_db?db_type=postgres`
- `POST /switch_db?db_type=chromadb`
- `POST /switch_db?db_type=faiss`

---

## 🔐 PostgreSQL User Storage & Authentication

User authentication defaults to your local machine PostgreSQL instance:

```env
USER_DB_TYPE=postgres
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
```

If PostgreSQL is not used or unreachable, the system automatically falls back to `adk-backend/data/users.json`.

---

## 📤 Department Document Management & Upload

Users can upload documents directly into department knowledge bases with automatic vector indexing:

- **Endpoint**: `POST /documents/upload` or `POST /api/v1/documents/upload`
- **Supported Formats**: Markdown (`.md`), Plain Text (`.txt`), CSV (`.csv`)
- **Parameters**: `file`, `role` (department name), `auto_index` (boolean)
- **Role Permissions**:
  - `c-suite`: Unrestricted upload access to all departments (`finance`, `hr`, `engineering`, `marketing`, `general`).
  - Department roles (`finance`, `hr`, `engineering`, `marketing`): Can upload to their department and `general`.
  - `employee`: Can only upload to `general`.

---

## 🚀 Setup & Running the Server

### 1. Start the Server

From the `adk-backend` folder:

```bash
cd adk-backend
python run.py
```

Or using `uvicorn` directly:

```bash
cd adk-backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Access the Interactive API Docs

- **Swagger UI (Interactive)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc (Alternative Spec)**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **OpenAPI JSON**: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)

---

## 🎮 Swagger UI Interactive Guide

Open [http://localhost:8000/docs](http://localhost:8000/docs) in your browser:

### 1. Authorize via Swagger UI (OAuth2 Bearer Token)
1. Click the green **Authorize 🔓** button at the top right of the Swagger UI.
2. In the popup dialog, enter username `admin` and password `password123`.
3. Click **Authorize** -> **Close**.
4. Swagger UI will now automatically attach `Authorization: Bearer <token>` to all protected endpoints!

### 2. Inspect Google ADK Agents (`GET /adk/agents`)
1. Expand the **Google Agent Development Kit (ADK)** section.
2. Click `GET /adk/agents` -> **Execute**.
3. View the registered agents (`itcellbot_supervisor`, `finance_agent`, `hr_agent`, etc.), their Gemini model, instructions, and tools!

### 3. Chat with ChatBot (`POST /rag_chat`)
1. Expand the **Chat & RAG** section.
2. Click `POST /rag_chat` -> **Try it out**.
3. Select your role (e.g., `finance`) and type a question:
   ```json
   {
     "query": "What was our quarterly revenue performance reported?",
     "role": "finance",
     "top_k": 10
   }
   ```
4. Click **Execute**. View ChatBot's answer, retrieved document sources, latency, and the responding Google ADK agent!

### 4. Test RBAC Scope Denial
Try asking an Engineering question while using the Finance role:
```json
{
  "query": "Explain Kubernetes container deployment and microservices architecture",
  "role": "finance"
}
```
**ChatBot Response:**
> *"Access denied. This information is restricted outside your finance access."*

---

## 🔐 Role-Based Access Control (RBAC)

| Role | Permitted Access Scope | Data Sources Indexed |
|---|---|---|
| **`c-suite`** | Full access across all departments | All (`finance`, `hr`, `marketing`, `engineering`, `general`) |
| **`finance`** | Budgets, revenue, financial statements, and general policies | `finance/` + `general/` |
| **`hr`** | Employee directory, leave balance, attendance, payroll, policies | `hr/` + `general/` |
| **`marketing`** | Marketing campaigns, leads, customer metrics, market reports | `marketing/` + `general/` |
| **`engineering`** | Architecture blueprints, CI/CD, release notes, DevOps docs | `engineering/` + `general/` |
| **`employee`** | Employee handbook, onboarding, general company policies | `general/` |

---

## 📋 API Endpoints Reference

All endpoints are available both at `/api/v1/...` and directly at root `/...` for backward compatibility.

### 🤖 Google Agent Development Kit (ADK)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/adk/agents` | List all configured ADK agents, models, tools, and sub-agents |
| `POST` | `/adk/chat` | Direct ADK agent chat invocation with session tracking |

### 🔐 Authentication & RBAC

| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/login` | Authenticate & obtain JWT access token (supports OAuth2 form & JSON) | `username`, `password` |
| `POST` | `/register` | Register new user account with assigned department role | `username`, `password`, `role` |
| `POST` | `/logout` | Invalidate user session | `username` |
| `GET` | `/me` | Get profile of the current authenticated user | *(Requires Bearer Token)* |
| `GET` | `/get_user_status` | Check if a user is logged in and their role | `?username=...` |
| `GET` | `/protected` | Test token verification and role inspection | *(Requires Bearer Token)* |
| `GET` | `/users` | List all registered users (C-Suite only) | *(Requires Bearer Token)* |

### 💬 Chat & RAG

| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/rag_chat` | Submit question to ChatBot via Google ADK with role-scoped retrieval | `{"query": "...", "role": "finance", "top_k": 10}` |
| `GET` | `/history` | Fetch recent multi-turn conversation memory for a role | `?role=finance` |
| `POST` | `/clear_history` | Reset conversation memory for a role | `?role=finance` |

### 📁 Knowledge Base & Vectors

| Method | Endpoint | Description | Request Body |
|---|---|---|---|
| `POST` | `/build_vectors` | Ingest and embed `.md` and `.csv` files into active vector store | `{"roles": ["finance"], "reset": true, "db_type": "chromadb"}` |
| `GET` | `/vector_status` | Inspect indexed chunk counts, readiness, and active backend | None |
| `POST` | `/switch_db` | Switch active vector engine between `postgres`, `chromadb`, and `faiss` | `?db_type=chromadb` |
| `GET` | `/roles` | View role-to-data access permission mapping | None |

### 📄 Document Management & Upload (RBAC Enforced)

| Method | Endpoint | Description | Request Form / Params |
|---|---|---|---|
| `POST` | `/documents/upload` | Upload & index file (`.md`, `.txt`, `.csv`) into role knowledge base | Form: `file`, `role`, `auto_index` (Bearer Auth) |
| `GET` | `/documents` | List uploaded documents filtered by authenticated user's role | Query: `role` (optional, Bearer Auth) |
| `DELETE` | `/documents/{role}/{filename}` | Delete document and automatically re-index role vectors | Path: `role`, `filename` (Bearer Auth) |

### 🏥 Health & System

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check heartbeat |
| `GET` | `/info` | Runtime system information, active vector DB, Google ADK models, and paths |

---

## 👥 Pre-Seeded Demo Accounts

| Username | Password | Role | Access Scope |
|---|---|---|---|
| `admin` | `password123` | `c-suite` | Full access across all departments |
| `finance_user` | `password123` | `finance` | Financial statements, reports, and handbook |
| `hr_user` | `password123` | `hr` | Employee CSV data, attendance, leave, handbook |
| `eng_user` | `password123` | `engineering` | Engineering master doc & handbook |
| `mkt_user` | `password123` | `marketing` | Marketing reports (Q1–Q4) & handbook |
| `emp_user` | `password123` | `employee` | Employee handbook & policies |

---

## ⚙️ Environment Configuration & Secrets

All secrets and configuration parameters are configured in `adk-backend/.env`:

```env
# Google Agent Development Kit (ADK) & Gemini Configuration
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
ADK_APP_NAME=itcellbot_adk

# Groq LLM Configuration (Required for live LLaMA-3 text generation)
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama3-8b-8192

# Vector Database Selection (Postgres vs ChromaDB vs FAISS)
VECTOR_DB_TYPE=chromadb

# PostgreSQL Connection Configuration
USER_DB_TYPE=postgres
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password

# JWT Authentication & Security
SECRET_KEY=supersecretkey_chatbot_enterprise_rbac_2026
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Server Settings
HOST=0.0.0.0
PORT=8000
```
