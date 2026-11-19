from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class VectorDBType(str, Enum):
    postgres = "postgres"
    chromadb = "chromadb"
    faiss = "faiss"


class SwitchDBRequest(BaseModel):
    db_type: Optional[VectorDBType] = Field(
        None,
        example="postgres",
        description="Target vector database to switch to ('postgres' as primary, 'chromadb' as secondary, 'faiss' as tertiary)"
    )


class BuildVectorsRequest(BaseModel):
    roles: Optional[List[str]] = Field(
        None,
        example=["finance", "engineering", "hr", "marketing", "general"],
        description="List of specific roles to index. If None or empty, all role directories are indexed."
    )
    chunk_size: int = Field(
        default=500,
        ge=100,
        le=2000,
        description="Character size of text chunks"
    )
    chunk_overlap: int = Field(
        default=50,
        ge=0,
        le=500,
        description="Character overlap between consecutive chunks"
    )
    reset: bool = Field(
        default=True,
        description="Whether to purge old vector files before indexing"
    )
    db_type: Optional[str] = Field(
        None,
        example="postgres",
        description="Override vector database type for this build ('postgres', 'chromadb', or 'faiss'). Defaults to env setting."
    )


class RoleVectorStatus(BaseModel):
    role: str = Field(..., description="Role category")
    chunks_count: int = Field(..., description="Number of text chunks embedded")
    documents_count: int = Field(..., description="Number of raw source files processed")
    ready: bool = Field(..., description="Whether vector index is ready for retrieval")
    file_sources: List[str] = Field(default=[], description="List of source files processed")
    status_message: str = Field(..., description="Status summary for this role")
    db_type: Optional[str] = Field(default="postgres", description="Vector database engine")


class BuildVectorsResponse(BaseModel):
    status: str = Field(default="completed", description="Overall vector build status")
    message: str = Field(..., description="Summary message")
    active_vector_db: str = Field(..., description="Active vector database used ('postgres', 'chromadb', or 'faiss')")
    total_roles_processed: int = Field(..., description="Count of roles processed")
    total_chunks: int = Field(..., description="Total text chunks embedded")
    details: Dict[str, RoleVectorStatus] = Field(..., description="Detailed result per role")


class VectorStoreStatusResponse(BaseModel):
    status: str = Field(..., description="Overall vector store readiness")
    active_vector_db: str = Field(..., description="Current active vector database ('postgres' as primary, 'chromadb' as secondary, 'faiss' as tertiary)")
    primary_vector_db: str = Field(default="postgres", description="Primary vector database")
    secondary_vector_db: str = Field(default="chromadb", description="Secondary vector database")
    tertiary_vector_db: str = Field(default="faiss", description="Tertiary vector database")
    vector_dir: str = Field(..., description="Directory or identifier where vector stores reside")
    available_backends: List[str] = Field(default=["postgres", "chromadb", "faiss"], description="Supported vector backends")
    roles: Dict[str, RoleVectorStatus] = Field(..., description="Status of each role store")
