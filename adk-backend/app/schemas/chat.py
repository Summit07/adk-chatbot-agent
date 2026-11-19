from typing import Optional, List
from pydantic import BaseModel, Field
from app.schemas.auth import RoleEnum


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        example="What was the total revenue reported in the quarterly report?",
        description="The question or query for ITcellBot"
    )
    role: RoleEnum = Field(
        ...,
        example=RoleEnum.FINANCE,
        description="User department role determining access scope"
    )
    top_k: int = Field(
        default=10,
        ge=1,
        le=25,
        description="Number of relevant document chunks to retrieve"
    )


class DocumentSource(BaseModel):
    filename: str = Field(..., description="Source document file name")
    role: str = Field(..., description="Role data category")
    snippet: str = Field(..., description="Excerpt of the retrieved context")
    similarity_score: Optional[float] = Field(None, description="Relevance score (higher is more relevant)")


class ChatResponse(BaseModel):
    response: str = Field(..., description="ITcellBot's answer or scope denial notice")
    role: str = Field(..., description="Role under which query was executed")
    query: str = Field(..., description="Original user question")
    sources: List[DocumentSource] = Field(default=[], description="Retrieved context sources")
    latency_ms: Optional[float] = Field(None, description="Processing time in milliseconds")
    adk_agent: Optional[str] = Field(default=None, description="Google ADK agent that resolved this request")
    model: Optional[str] = Field(default=None, description="Gemini or fallback model used")


class ChatTurn(BaseModel):
    user_query: str = Field(..., description="User query")
    bot_response: str = Field(..., description="Bot reply")


class ChatHistoryResponse(BaseModel):
    role: str = Field(..., description="Role identifier")
    total_turns: int = Field(..., description="Number of recent chat turns stored in memory")
    history: List[ChatTurn] = Field(default=[], description="List of recent exchanges")
