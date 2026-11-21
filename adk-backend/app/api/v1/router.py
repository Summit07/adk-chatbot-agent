from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.adk import router as adk_router
from app.api.v1.endpoints.vectors import router as vectors_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.observability import router as observability_router
from app.api.v1.endpoints.rate_limit import router as rate_limit_router

api_v1_router = APIRouter()

# Group sub-routers with logical prefixes for API v1
api_v1_router.include_router(auth_router, prefix="/auth")
api_v1_router.include_router(chat_router, prefix="/chat")
api_v1_router.include_router(adk_router)
api_v1_router.include_router(vectors_router, prefix="/vectors")
api_v1_router.include_router(documents_router, prefix="/documents")
api_v1_router.include_router(health_router, prefix="/system")
api_v1_router.include_router(observability_router)
api_v1_router.include_router(rate_limit_router)

__all__ = ["api_v1_router"]
