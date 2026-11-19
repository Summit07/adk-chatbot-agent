import os
import sys
from datetime import datetime
from fastapi import APIRouter

from app.core.config import settings
from app.core.database import user_db
from app.services.vector_service import vector_service
from app.schemas.common import HealthResponse, SystemInfoResponse

router = APIRouter(prefix="", tags=["Health & System"])


@router.get(
    "/health",
    summary="Health check",
    response_model=HealthResponse,
    description="Returns service health status and API version."
)
def health_check():
    return HealthResponse(
        status="healthy",
        app_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        timestamp=datetime.utcnow().isoformat()
    )


@router.get(
    "/info",
    summary="System information",
    response_model=SystemInfoResponse,
    description="Returns system configuration details, Google ADK models, role mappings, and vector database status."
)
def system_info():
    users = user_db.list_all()
    active_db = vector_service.active_db_type
    active_dir = vector_service.active_store.persist_dir

    groq_key = (os.getenv("GROQ_API_KEY") or settings.GROQ_API_KEY or "").strip()
    groq_configured = bool(groq_key and groq_key != "your_groq_api_key_here")

    google_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or settings.GEMINI_API_KEY
        or settings.GOOGLE_API_KEY
        or ""
    ).strip()
    google_configured = bool(google_key and google_key not in ["your_gemini_api_key_here", "your_google_api_key_here"])

    return SystemInfoResponse(
        app_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        python_version=sys.version.split()[0],
        framework="Google Agent Development Kit (ADK) + FastAPI",
        gemini_model=settings.GEMINI_MODEL,
        groq_model=settings.GROQ_MODEL,
        google_api_key_configured=google_configured,
        groq_api_key_configured=groq_configured,
        embedding_model=settings.EMBEDDING_MODEL_NAME,
        active_vector_db=active_db,
        primary_vector_db="postgres",
        secondary_vector_db="chromadb",
        tertiary_vector_db="faiss",
        user_db_type=settings.USER_DB_TYPE,
        roles=settings.VALID_ROLES,
        data_dir=settings.DATA_DIR,
        vector_dir=active_dir,
        total_users_registered=len(users)
    )
