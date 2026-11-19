import os
import re
import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query

from app.schemas.document import (
    DocumentItem,
    RoleDocumentsSummary,
    DocumentUploadResponse,
    DocumentDeleteResponse,
)
from app.core.config import settings
from app.services.vector_service import vector_service
from app.api.deps import get_current_user

router = APIRouter(prefix="", tags=["Document Management & Upload"])

ALLOWED_EXTENSIONS = {".md", ".markdown", ".txt", ".csv"}
VALID_DATA_ROLES = ["engineering", "finance", "general", "hr", "marketing"]


def _check_upload_permission(user_role: str, target_role: str) -> None:
    """Validates that the authenticated user's role is allowed to upload/modify documents for target_role."""
    user_role_clean = user_role.lower().strip()
    target_role_clean = target_role.lower().strip()

    if target_role_clean not in VALID_DATA_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid target role '{target_role}'. Valid department categories are: {VALID_DATA_ROLES}"
        )

    # C-suite executive has universal access to all departments
    if user_role_clean == "c-suite":
        return

    allowed_roles = [r.lower().strip() for r in settings.ROLE_DATA_MAPPING.get(user_role_clean, [])]
    if target_role_clean not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Access Denied: Your role '{user_role}' is not authorized to manage documents "
                f"for the '{target_role}' department. Your accessible categories: {allowed_roles}"
            )
        )


@router.post(
    "/upload",
    summary="Upload and index department role document",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    description="""
Uploads a document file (**Markdown .md**, **Plain Text .txt**, or **CSV .csv**) for a specific department.
Enforces strict **Role-Based Access Control (RBAC)**:
- **C-Suite (Admin)**: Can upload documents to any department (`finance`, `hr`, `engineering`, `marketing`, `general`).
- **Department Roles** (`finance`, `hr`, `engineering`, `marketing`): Can upload to their department and `general`.
- **Employee**: Can only upload to `general`.

When `auto_index` is True, the document is immediately chunked, embedded via SentenceTransformers,
and indexed into the active vector store (**ChromaDB**, **FAISS**, or **PostgreSQL pgvector**).
"""
)
async def upload_document(
    file: UploadFile = File(..., description="Document file (.md, .txt, .csv) to upload"),
    role: str = Form(..., description="Target department role (e.g. 'finance', 'hr', 'engineering', 'marketing', 'general')"),
    auto_index: bool = Form(True, description="Whether to immediately embed and index into the active vector database"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    target_role = role.lower().strip()
    user_role = current_user.get("role", "employee")
    _check_upload_permission(user_role, target_role)

    # 1. Validate file name and extension
    orig_name = os.path.basename(file.filename or "")
    if not orig_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a non-empty filename."
        )

    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed extensions are: {sorted(list(ALLOWED_EXTENSIONS))}"
        )

    # 2. Sanitize file name
    safe_name = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", orig_name)

    # 3. Read content and validate size (up to 25 MB)
    content_bytes = await file.read()
    file_size = len(content_bytes)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty (0 bytes)."
        )

    max_size = 25 * 1024 * 1024  # 25 MB
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size ({round(file_size / (1024*1024), 2)}MB) exceeds maximum limit of 25MB."
        )

    # 4. Save file to target role directory
    target_dir = os.path.join(settings.DATA_DIR, target_role)
    os.makedirs(target_dir, exist_ok=True)
    destination_path = os.path.join(target_dir, safe_name)

    with open(destination_path, "wb") as f:
        f.write(content_bytes)

    # 5. Automatically re-index vector store if requested
    chunks_count = 0
    if auto_index:
        try:
            chunks_count = vector_service.index_role_documents(target_role)
        except Exception as e:
            print(f"⚠️ Vector indexing warning after upload: {e}")

    rel_path = os.path.relpath(destination_path, os.path.dirname(settings.DATA_DIR))

    return DocumentUploadResponse(
        status="success",
        filename=safe_name,
        role=target_role,
        file_path=rel_path,
        file_size_bytes=file_size,
        chunks_indexed=chunks_count,
        active_vector_db=vector_service.active_db_type,
        message=(
            f"Successfully uploaded '{safe_name}' to {target_role}. "
            f"Indexed {chunks_count} chunks into {vector_service.active_db_type.upper()}."
        )
    )


@router.get(
    "",
    summary="List role documents",
    response_model=List[RoleDocumentsSummary],
    description="Lists all documents available in department directories, filtered by the authenticated user's RBAC scope."
)
def list_documents(
    role: Optional[str] = Query(None, description="Filter by specific role (optional)"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    user_role = current_user.get("role", "employee").lower().strip()

    if user_role == "c-suite":
        allowed_roles = VALID_DATA_ROLES
    else:
        allowed_roles = [r.lower().strip() for r in settings.ROLE_DATA_MAPPING.get(user_role, ["general"])]

    if role:
        req_role = role.lower().strip()
        if req_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access Denied: You cannot view documents for role '{role}'."
            )
        target_roles = [req_role]
    else:
        target_roles = [r for r in VALID_DATA_ROLES if r in allowed_roles]

    results: List[RoleDocumentsSummary] = []

    for r in target_roles:
        r_dir = os.path.join(settings.DATA_DIR, r)
        doc_items: List[DocumentItem] = []
        total_size = 0

        if os.path.exists(r_dir) and os.path.isdir(r_dir):
            for fname in sorted(os.listdir(r_dir)):
                fpath = os.path.join(r_dir, fname)
                if not os.path.isfile(fpath):
                    continue

                ext = os.path.splitext(fname)[1].lower()
                if ext not in ALLOWED_EXTENSIONS:
                    continue

                stat = os.stat(fpath)
                size = stat.st_size
                mtime = datetime.datetime.fromtimestamp(stat.st_mtime).isoformat()
                total_size += size

                preview = None
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        preview = f.read(200).strip()
                except Exception:
                    pass

                doc_items.append(DocumentItem(
                    filename=fname,
                    role=r,
                    file_type=ext,
                    file_size_bytes=size,
                    last_modified=mtime,
                    preview=preview
                ))

        results.append(RoleDocumentsSummary(
            role=r,
            documents_count=len(doc_items),
            total_size_bytes=total_size,
            documents=doc_items
        ))

    return results


@router.delete(
    "/{role}/{filename}",
    summary="Delete a role document",
    response_model=DocumentDeleteResponse,
    description="Deletes a document from the specified department role directory and updates the vector index."
)
def delete_document(
    role: str,
    filename: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    target_role = role.lower().strip()
    user_role = current_user.get("role", "employee")
    _check_upload_permission(user_role, target_role)

    safe_name = os.path.basename(filename)
    target_dir = os.path.join(settings.DATA_DIR, target_role)
    file_path = os.path.join(target_dir, safe_name)

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{safe_name}' not found in role '{target_role}'."
        )

    try:
        os.remove(file_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file: {str(e)}"
        )

    remaining_chunks = vector_service.index_role_documents(target_role)

    return DocumentDeleteResponse(
        status="success",
        filename=safe_name,
        role=target_role,
        remaining_chunks=remaining_chunks,
        message=f"Deleted '{safe_name}' from {target_role}. Vector index updated ({remaining_chunks} chunks remaining)."
    )
