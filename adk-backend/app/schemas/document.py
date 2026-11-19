from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentItem(BaseModel):
    filename: str = Field(..., description="Document file name")
    role: str = Field(..., description="Target department role")
    file_type: str = Field(..., description="Extension (.md, .csv, .txt)")
    file_size_bytes: int = Field(..., description="File size in bytes")
    last_modified: str = Field(..., description="ISO 8601 modification timestamp")
    preview: Optional[str] = Field(None, description="Short preview of document content")


class RoleDocumentsSummary(BaseModel):
    role: str = Field(..., description="Department role")
    documents_count: int = Field(..., description="Number of files")
    total_size_bytes: int = Field(..., description="Total size in bytes")
    documents: List[DocumentItem] = Field(default=[], description="List of documents in this role")


class DocumentUploadResponse(BaseModel):
    status: str = Field(default="success", description="Upload status")
    filename: str = Field(..., description="Uploaded file name")
    role: str = Field(..., description="Assigned role directory")
    file_path: str = Field(..., description="Saved file path relative to backend")
    file_size_bytes: int = Field(..., description="Uploaded file size in bytes")
    chunks_indexed: int = Field(..., description="Number of text chunks embedded into vector store")
    active_vector_db: str = Field(..., description="Active vector store engine ('postgres', 'chromadb', or 'faiss')")
    message: str = Field(..., description="Status summary message")


class DocumentDeleteResponse(BaseModel):
    status: str = Field(default="success", description="Deletion status")
    filename: str = Field(..., description="Deleted file name")
    role: str = Field(..., description="Role directory from which file was deleted")
    remaining_chunks: int = Field(..., description="Number of chunks remaining after re-indexing")
    message: str = Field(..., description="Status message")
