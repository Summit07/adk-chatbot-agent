from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="healthy", example="healthy")
    app_name: str = Field(..., example="ChatBot Google ADK RBAC API")
    version: str = Field(..., example="2.0.0")
    timestamp: str = Field(...)


class SystemInfoResponse(BaseModel):
    app_name: str
    version: str
    python_version: str
    framework: str = "Google Agent Development Kit (ADK) + FastAPI"
    gemini_model: str
    groq_model: str = "llama3-8b-8192"
    google_api_key_configured: bool
    groq_api_key_configured: bool = False
    embedding_model: str
    active_vector_db: str
    primary_vector_db: str = "postgres"
    secondary_vector_db: str = "chromadb"
    tertiary_vector_db: Optional[str] = "faiss"
    user_db_type: Optional[str] = "postgres"
    roles: List[str]
    data_dir: str
    vector_dir: str
    total_users_registered: int
