import sys
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

# Ensure adk-backend directory is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.core.config import settings
from app.api.v1.router import api_v1_router
from app.api.v1.endpoints.auth import router as root_auth_router
from app.api.v1.endpoints.chat import router as root_chat_router
from app.api.v1.endpoints.adk import router as root_adk_router
from app.api.v1.endpoints.vectors import router as root_vectors_router
from app.api.v1.endpoints.health import router as root_health_router
from app.api.v1.endpoints.documents import router as root_documents_router
from app.api.v1.endpoints.observability import router as root_observability_router
from app.api.v1.endpoints.rate_limit import router as root_rate_limit_router
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.observability.middleware import ObservabilityMiddleware
from app.observability.logger import obs_logger


# Define OpenAPI tags for Swagger UI organization
tags_metadata = [
    {
        "name": "Google Agent Development Kit (ADK)",
        "description": "Google ADK agent inspection, multi-agent orchestration, tools, and direct session chat.",
    },
    {
        "name": "Authentication & RBAC",
        "description": "User registration, login, JWT token issuance, session status, and role inspection.",
    },
    {
        "name": "Chat & RAG",
        "description": "ITcellBot conversational assistant powered by Google ADK with role-gated retrieval and Gemini.",
    },
    {
        "name": "Document Management & Upload",
        "description": "Role-gated document upload, indexing, listing, and deletion for department knowledge bases.",
    },
    {
        "name": "Knowledge Base & Vectors",
        "description": "Generate, inspect, and manage switchable vector stores (Postgres pgvector, ChromaDB, FAISS).",
    },
    {
        "name": "Health & System",
        "description": "Service diagnostic endpoints and runtime configuration.",
    },
    {
        "name": "Observability & Telemetry",
        "description": "Distributed tracing waterfalls, real-time metrics (Prometheus / JSON), and structured log inspection.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    print("🚀 Initializing ITcellBot Google ADK RBAC Backend...")
    print(f"🤖 Google ADK Model: {settings.GEMINI_MODEL}")
    print(f"📁 Resources Data Dir: {settings.DATA_DIR}")
    print(f"📁 Active Vector Store: {settings.VECTOR_DIR}")
    print(f"📁 Users Database: {settings.DB_FILE}")
    print(f"📖 Swagger UI Documentation: http://{settings.HOST}:{settings.PORT}/docs")
    yield
    print("🛑 Shutting down ITcellBot Google ADK Backend.")


def create_application() -> FastAPI:
    """FastAPI application factory."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.DESCRIPTION,
        version=settings.VERSION,
        openapi_tags=tags_metadata,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        swagger_ui_parameters={
            "docExpansion": "list",
            "filter": True,
            "persistAuthorization": True,
            "syntaxHighlight.theme": "monokai",
            "tryItOutEnabled": True
        }
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Observability: Distributed Tracing, Prometheus Metrics & Contextual Logging
    app.add_middleware(ObservabilityMiddleware)

    # Redis Rate Limiting & Denial of Service Protection
    app.add_middleware(RateLimitMiddleware)

    # 1. Mount API v1 router with /api/v1 prefix
    app.include_router(api_v1_router, prefix=settings.API_V1_STR)

    # 2. Mount root alias routers for backwards compatibility and clean URLs
    app.include_router(root_adk_router)
    app.include_router(root_auth_router)
    app.include_router(root_chat_router)
    app.include_router(root_vectors_router)
    app.include_router(root_documents_router, prefix="/documents")
    app.include_router(root_health_router)
    app.include_router(root_observability_router)
    app.include_router(root_rate_limit_router)

    # Root redirect to Swagger UI
    @app.get("/", include_in_schema=False)
    def root_redirect():
        return RedirectResponse(url="/docs")

    return app


app = create_application()
