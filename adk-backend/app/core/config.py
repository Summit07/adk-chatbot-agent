import os
from typing import List, Dict, Optional, Any
from pydantic import model_validator
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    # App info
    PROJECT_NAME: str = "ChatBot Google ADK RBAC API"
    VERSION: str = "2.0.0"
    DESCRIPTION: str = """
# 🤖 ChatBot – Google Agent Development Kit (ADK) RBAC AI Assistant API

An enterprise-grade FastAPI backend powered by **Google's Agent Development Kit (ADK)** and Gemini models.
Features **Role-Based Access Control (RBAC)**, **PostgreSQL & JWT Authentication**, **Multi-Turn ADK Session Memory**,
and **Retrieval-Augmented Generation (RAG)** with switchable 3-way vector stores (**PostgreSQL pgvector / ChromaDB / FAISS**).

---

### 🌟 Powered by Google Agent Development Kit (ADK)
- **Code-First Agent Architecture**: Built on `google.adk.agents.Agent` and `google.adk.runners.Runner`.
- **Specialized Department Agents**: Dedicated ADK agents for Finance, HR, Engineering, Marketing, General, and C-Suite.
- **Native Tool Calling**: Function tools integrated with vectorized department knowledge retrieval.
- **Session & Memory Management**: Multi-turn conversation handling via ADK's `InMemorySessionService` and `Runner.run_async`.
- **Gemini Model Support**: Optimized for Google Gemini (`gemini-2.5-flash-lite`, `gemini-2.0-flash`, `gemini-1.5-flash`).

---

### 🔐 Role-Based Access Scope

| Role | Access Scope |
|---|---|
| **C-Level Executive (`c-suite`)** | Full cross-department access (Finance, HR, Engineering, Marketing, General) |
| **Finance (`finance`)** | Financial summaries, quarterly reports, budget & expense records, general policies |
| **HR (`hr`)** | Employee directory, leave balance, attendance, payroll, general policies |
| **Marketing (`marketing`)** | Marketing campaigns, leads, quarterly market performance reports, general policies |
| **Engineering (`engineering`)** | Architecture blueprints, DevOps, CI/CD, release notes, general policies |
| **Employee (`employee` / `general`)** | Company handbook, leave policies, onboarding, employee benefits |

---

### 🗄️ 3-Way Vector Database Selection (Switchable via .env or /switch_db)
- **Primary**: `VECTOR_DB_TYPE=postgres` (PostgreSQL `pgvector` table `document_chunks`)
- **Secondary**: `VECTOR_DB_TYPE=chromadb` (Stored in `chroma_db/`)
- **Tertiary**: `VECTOR_DB_TYPE=faiss` (Stored in `faiss_vectors/`)
    """

    API_V1_STR: str = "/api/v1"

    # Server settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Security & JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecretkey_chatbot_enterprise_rbac_2026")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # Google Agent Development Kit (ADK) & Gemini Configuration
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
    ADK_APP_NAME: str = os.getenv("ADK_APP_NAME", "itcellbot_adk")

    # Groq LLM Configuration (LLaMA-3 Inference)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama3-8b-8192")

    # Embeddings
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # Chunking
    DEFAULT_CHUNK_SIZE: int = 500
    DEFAULT_CHUNK_OVERLAP: int = 50

    # Paths (all default within adk-backend directory)
    BACKEND_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    WORKSPACE_DIR: str = os.path.dirname(BACKEND_DIR)

    # Primary data directory containing markdown and CSV files inside adk-backend/
    DATA_DIR: str = os.getenv("DATA_DIR", "resources/data")

    # Users database settings: 'postgres' (primary) or 'json' (secondary fallback)
    USER_DB_TYPE: str = os.getenv("USER_DB_TYPE", "postgres").lower().strip()
    DB_FILE: str = os.getenv("DB_FILE", "data/users.json")

    # PostgreSQL Local Machine Connection Configuration
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "postgres")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "password")
    DATABASE_URL: Optional[str] = os.getenv("DATABASE_URL", None)

    # Redis & Rate Limiting Configuration
    REDIS_HOST: str = os.getenv("REDIS_HOST", "127.0.0.1")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", None)
    REDIS_URL: Optional[str] = os.getenv("REDIS_URL", None)

    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() in ("true", "1", "yes")
    # Auth routes: 3 req/sec -> Ban for 1 hour (3600s)
    AUTH_RATE_LIMIT_PER_SEC: int = int(os.getenv("AUTH_RATE_LIMIT_PER_SEC", "3"))
    AUTH_BAN_DURATION_SEC: int = int(os.getenv("AUTH_BAN_DURATION_SEC", "3600"))

    # Overall other routes: 5 req/sec burst limit and 250 req/min limit -> Ban for 30 minutes (1800s)
    GENERAL_RATE_LIMIT_PER_SEC: int = int(os.getenv("GENERAL_RATE_LIMIT_PER_SEC", "5"))
    GENERAL_RATE_LIMIT_PER_MIN: int = int(os.getenv("GENERAL_RATE_LIMIT_PER_MIN", "250"))
    GENERAL_BAN_DURATION_SEC: int = int(os.getenv("GENERAL_BAN_DURATION_SEC", "1800"))

    # Vector Database Settings: Primary = postgres, Secondary = chromadb, Tertiary = faiss
    VECTOR_DB_TYPE: str = os.getenv("VECTOR_DB_TYPE", "chromadb").lower().strip()
    PRIMARY_VECTOR_DB: str = "postgres"
    SECONDARY_VECTOR_DB: str = "chromadb"
    TERTIARY_VECTOR_DB: str = "faiss"

    CHROMA_PERSIST_DIRECTORY: str = os.getenv("CHROMA_PERSIST_DIRECTORY", "chroma_db")
    FAISS_PERSIST_DIRECTORY: str = os.getenv("FAISS_PERSIST_DIRECTORY", "faiss_vectors")

    @model_validator(mode="after")
    def resolve_paths(self):
        """Ensures all relative paths resolve securely inside the adk-backend directory."""
        if not os.path.isabs(self.DATA_DIR):
            self.DATA_DIR = os.path.join(self.BACKEND_DIR, self.DATA_DIR)
        if not os.path.isabs(self.DB_FILE):
            self.DB_FILE = os.path.join(self.BACKEND_DIR, self.DB_FILE)
        if not os.path.isabs(self.CHROMA_PERSIST_DIRECTORY):
            self.CHROMA_PERSIST_DIRECTORY = os.path.join(self.BACKEND_DIR, self.CHROMA_PERSIST_DIRECTORY)
        if not os.path.isabs(self.FAISS_PERSIST_DIRECTORY):
            self.FAISS_PERSIST_DIRECTORY = os.path.join(self.BACKEND_DIR, self.FAISS_PERSIST_DIRECTORY)
        return self

    @property
    def active_api_key(self) -> str:
        """Returns any active Gemini, Google, or Groq API key."""
        return (
            self.GEMINI_API_KEY
            or self.GOOGLE_API_KEY
            or self.GROQ_API_KEY
            or os.getenv("GEMINI_API_KEY", "")
            or os.getenv("GOOGLE_API_KEY", "")
            or os.getenv("GROQ_API_KEY", "")
        )

    @property
    def active_llm_model(self) -> str:
        """Returns active model identifier based on available keys."""
        if self.GROQ_API_KEY or os.getenv("GROQ_API_KEY"):
            return self.GROQ_MODEL
        return self.GEMINI_MODEL

    @property
    def VECTOR_DIR(self) -> str:
        """Returns the active vector store directory or identifier."""
        current_type = os.getenv("VECTOR_DB_TYPE", self.VECTOR_DB_TYPE).lower().strip()
        if current_type == "faiss":
            return self.FAISS_PERSIST_DIRECTORY
        elif current_type == "chromadb":
            return self.CHROMA_PERSIST_DIRECTORY
        return "PostgreSQL (pgvector)"

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:8501",  # Streamlit
        "http://localhost:3000",  # React / Next
        "http://localhost:8000",  # FastAPI docs
        "http://127.0.0.1:8501",
        "http://127.0.0.1:8000",
        "*"
    ]

    # Predefined valid roles
    VALID_ROLES: List[str] = [
        "engineering",
        "marketing",
        "finance",
        "hr",
        "employee",
        "c-suite",
        "general"
    ]

    # Role document mapping
    ROLE_DATA_MAPPING: Dict[str, List[str]] = {
        "engineering": ["engineering", "general"],
        "marketing": ["marketing", "general"],
        "finance": ["finance", "general"],
        "hr": ["hr", "general"],
        "employee": ["general"],
        "general": ["general"],
        "c-suite": ["engineering", "finance", "hr", "marketing", "general"],
    }

    class Config:
        case_sensitive = True
        extra = "allow"


settings = Settings()
