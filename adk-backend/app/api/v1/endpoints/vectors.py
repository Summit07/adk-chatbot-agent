import os
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, status, Query

from app.schemas.vector import (
    BuildVectorsRequest,
    BuildVectorsResponse,
    VectorStoreStatusResponse,
    VectorDBType,
    SwitchDBRequest,
)
from app.schemas.auth import MessageResponse
from app.services.vector_service import vector_service
from app.core.config import settings

router = APIRouter(prefix="", tags=["Knowledge Base & Vectors"])


@router.post(
    "/build_vectors",
    summary="Build and index role vector stores",
    response_model=BuildVectorsResponse,
    description="""
Scans the `adk-backend/resources/data` folder, loads all **Markdown (.md)** and **CSV (.csv)** documents,
splits them into contextual chunks, computes embeddings via **SentenceTransformers**,
and saves optimized vector stores for each department role into the active vector database
(**ChromaDB as Primary**, **FAISS as Secondary**, or **PostgreSQL pgvector**).
"""
)
def build_vectors(request: Optional[BuildVectorsRequest] = None):
    try:
        roles = request.roles if request else None
        chunk_size = request.chunk_size if request else settings.DEFAULT_CHUNK_SIZE
        chunk_overlap = request.chunk_overlap if request else settings.DEFAULT_CHUNK_OVERLAP
        reset = request.reset if request else True
        db_type = request.db_type if request else None

        result = vector_service.build_vectors(
            roles=roles,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            reset=reset,
            db_type=db_type
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Vector building failed: {str(e)}"
        )


@router.get(
    "/vector_status",
    summary="Check status of vector stores",
    response_model=VectorStoreStatusResponse,
    description="""
Returns status of the active vector database (**PostgreSQL pgvector**, **ChromaDB**, or **FAISS**),
including chunk counts, source file lists, and readiness state.
"""
)
def vector_status():
    return vector_service.get_status()


@router.post(
    "/switch_db",
    summary="Switch active vector database (PostgreSQL vs ChromaDB vs FAISS)",
    response_model=VectorStoreStatusResponse,
    description="""
Switches the active vector backend at runtime between:
- `postgres` (Primary - pgvector)
- `chromadb` (Secondary - ChromaDB)
- `faiss` (Tertiary - FAISS)
Can also be configured permanently in the `.env` file via `VECTOR_DB_TYPE=postgres`, `chromadb`, or `faiss`.
"""
)
def switch_vector_db(
    db_type: Optional[VectorDBType] = Query(None, description="Target vector database to switch to ('postgres', 'chromadb', or 'faiss')"),
    body: Optional[SwitchDBRequest] = None
):
    target = None
    if db_type is not None:
        target = db_type.value if hasattr(db_type, "value") else str(db_type)
    elif body is not None and body.db_type is not None:
        target = body.db_type.value if hasattr(body.db_type, "value") else str(body.db_type)

    if not target:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing 'db_type'. Please provide query parameter ?db_type=postgres|chromadb|faiss or JSON body {'db_type': 'postgres'|'chromadb'|'faiss'}."
        )

    clean_type = target.lower().strip()
    if clean_type not in ["postgres", "chromadb", "faiss"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid database type. Must be 'postgres', 'chromadb', or 'faiss'."
        )
    os.environ["VECTOR_DB_TYPE"] = clean_type
    settings.VECTOR_DB_TYPE = clean_type
    return vector_service.get_status()


@router.get(
    "/roles",
    summary="List available roles and access scopes",
    description="Returns the role-based access control mapping showing which document directories each role can query."
)
def list_role_mappings() -> Dict[str, Any]:
    return {
        "valid_roles": settings.VALID_ROLES,
        "role_data_mapping": settings.ROLE_DATA_MAPPING,
        "active_vector_db": vector_service.active_db_type,
        "primary_vector_db": "postgres",
        "secondary_vector_db": "chromadb",
        "tertiary_vector_db": "faiss",
        "framework": "Google Agent Development Kit (ADK)",
        "description": "C-Suite has complete cross-department access; departmental roles access their domain plus general handbook."
    }
