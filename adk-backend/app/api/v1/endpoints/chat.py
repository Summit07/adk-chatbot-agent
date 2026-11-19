from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ChatTurn,
    ChatHistoryResponse,
)
from app.schemas.auth import RoleEnum, MessageResponse
from app.services.adk_agent_service import adk_agent_service
from app.services.memory_service import memory_service
from app.api.deps import get_optional_user

router = APIRouter(prefix="", tags=["Chat & RAG"])


@router.post(
    "/rag_chat",
    summary="Query ITcellBot RAG Chatbot (Google ADK Powered)",
    response_model=ChatResponse,
    description="""
Submit a question to **ITcellBot** powered by the **Google Agent Development Kit (ADK)**:
- Routes to specialized department agents (Finance, HR, Engineering, Marketing, General, or C-Suite).
- Retrieves grounded document chunks accessible to the specified **role** from the active vector store (Postgres / ChromaDB / FAISS).
- Executes reasoning via **Google ADK Runner** and **Gemini models**.
- Strictly enforces RBAC boundaries: automatically denies cross-department unauthorized questions.
- Tracks multi-turn conversation memory and ADK sessions.
""",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": ChatRequest.model_json_schema()
                },
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "example": "What was our quarterly financial performance?",
                                "description": "The question for ITcellBot"
                            },
                            "role": {
                                "type": "string",
                                "enum": [r.value for r in RoleEnum],
                                "example": "finance",
                                "description": "User department role"
                            },
                            "top_k": {
                                "type": "integer",
                                "default": 10,
                                "description": "Number of chunks to retrieve"
                            }
                        },
                        "required": ["query", "role"]
                    }
                }
            },
            "required": True
        }
    }
)
async def rag_chat(
    request: Request,
    current_user: Optional[dict] = Depends(get_optional_user)
):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            data = await request.json()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")
    else:
        form = await request.form()
        data = dict(form)

    q_str = data.get("query")
    role_str = data.get("role")
    top_k = int(data.get("top_k", 10))

    if not q_str:
        raise HTTPException(status_code=400, detail="Missing required 'query' parameter.")
    if not role_str:
        raise HTTPException(status_code=400, detail="Missing required 'role' parameter.")

    # Username from optional token
    username = current_user.get("username") if current_user else None

    try:
        response = await adk_agent_service.run_chat(
            query=str(q_str).strip(),
            role=str(role_str).strip(),
            top_k=top_k,
            username=username
        )
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Google ADK chat generation error: {str(e)}"
        )


@router.get(
    "/history",
    summary="Get conversation history for a role",
    response_model=ChatHistoryResponse,
    description="Fetches recent multi-turn conversation history stored in ITcellBot's memory."
)
def get_history(role: RoleEnum, username: Optional[str] = None):
    mem_key = f"{username}_{role.value}" if username else role.value
    raw_history = memory_service.get_history(mem_key)
    turns = [ChatTurn(user_query=q, bot_response=a) for q, a in raw_history]
    return ChatHistoryResponse(
        role=role.value,
        total_turns=len(turns),
        history=turns
    )


@router.post(
    "/clear_history",
    summary="Clear conversation history",
    response_model=MessageResponse,
    description="Resets the in-memory chat history for the given role."
)
def clear_history(role: RoleEnum, username: Optional[str] = None):
    mem_key = f"{username}_{role.value}" if username else role.value
    cleared = memory_service.clear(mem_key)
    return MessageResponse(
        message=f"Conversation memory for '{role.value}' cleared successfully." if cleared else f"No active memory found for '{role.value}'.",
        status="cleared"
    )
