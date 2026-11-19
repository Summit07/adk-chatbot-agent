import asyncio
from typing import Optional
from app.schemas.chat import ChatResponse
from app.services.adk_agent_service import adk_agent_service


class RAGService:
    """Orchestrates RAG retrieval and generation delegated to Google ADK Agent Service."""

    async def chat_async(
        self,
        query: str,
        role: str,
        top_k: int = 10,
        username: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> ChatResponse:
        """Asynchronously executes chat using Google ADK."""
        return await adk_agent_service.run_chat(
            query=query,
            role=role,
            top_k=top_k,
            username=username,
            session_id=session_id
        )

    def chat(
        self,
        query: str,
        role: str,
        top_k: int = 10,
        username: Optional[str] = None
    ) -> ChatResponse:
        """Synchronous wrapper for backward compatibility."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # In running loop (e.g., inside FastAPI worker)
                import nest_asyncio
                nest_asyncio.apply()
                return loop.run_until_complete(
                    self.chat_async(query=query, role=role, top_k=top_k, username=username)
                )
            else:
                return loop.run_until_complete(
                    self.chat_async(query=query, role=role, top_k=top_k, username=username)
                )
        except Exception:
            return asyncio.run(
                self.chat_async(query=query, role=role, top_k=top_k, username=username)
            )


rag_service = RAGService()
