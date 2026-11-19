import os
import re
import time
from typing import List, Dict, Any, Optional, Tuple
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.core.config import settings
from app.adk.agents import get_agent_for_role, list_all_agents, itcellbot_supervisor
from app.services.vector_service import vector_service
from app.services.memory_service import memory_service
from app.services.llm_service import llm_service
from app.schemas.chat import DocumentSource, ChatResponse
from app.observability import trace_span, metrics, obs_logger


class ADKAgentService:
    """
    Core orchestrator for Google Agent Development Kit (ADK) agents,
    runners, multi-turn sessions, and role-based knowledge retrieval.
    """

    GREETING_PATTERNS = [
        r"^(hi|hello|hey|greetings|hiya|howdy)[\s!.,?]*$",
        r"^(hi|hello|hey)\s+(chatbot|bot|there|adk|itcellbot)[\s!.,?]*$",
        r"^(good\s+(morning|afternoon|evening|day))[\s!.,?]*$"
    ]

    def __init__(self):
        self.session_service = InMemorySessionService()
        self._runners: Dict[str, Runner] = {}
        self._init_runners()

    def _init_runners(self):
        """Initializes a Google ADK Runner for each configured agent."""
        for agent in list_all_agents():
            self._runners[agent.name] = Runner(
                agent=agent,
                app_name=settings.ADK_APP_NAME,
                session_service=self.session_service,
            )

    def get_runner_for_agent(self, agent: Agent) -> Runner:
        """Retrieves or creates a Google ADK Runner for an Agent."""
        if agent.name not in self._runners:
            self._runners[agent.name] = Runner(
                agent=agent,
                app_name=settings.ADK_APP_NAME,
                session_service=self.session_service,
            )
        return self._runners[agent.name]

    @classmethod
    def is_greeting_only(cls, text: str) -> bool:
        clean = text.lower().strip()
        for pat in cls.GREETING_PATTERNS:
            if re.match(pat, clean):
                return True
        return False

    async def run_chat(
        self,
        query: str,
        role: str,
        top_k: int = 10,
        username: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> ChatResponse:
        """
        Executes a conversation turn via Google ADK Agent and Runner with full RAG grounding.
        """
        start_time = time.time()
        clean_role = role.lower().strip()
        user_id = username or f"user_{clean_role}"

        # 1. Greeting Check
        if self.is_greeting_only(query):
            greeting = f"Hi, I’m ITcellBot (Google ADK). How can I assist you with your {clean_role} data today?"
            return ChatResponse(
                response=greeting,
                role=clean_role,
                query=query,
                sources=[],
                latency_ms=round((time.time() - start_time) * 1000, 2),
                adk_agent="itcellbot_supervisor",
                model=settings.GEMINI_MODEL
            )

        # 2. Select Google ADK Agent for the requested role
        agent = get_agent_for_role(clean_role)
        runner = self.get_runner_for_agent(agent)

        # 3. Retrieve relevant context from vector stores (Postgres / ChromaDB / FAISS)
        matches = vector_service.retrieve_context_for_role(role=clean_role, query=query, top_k=top_k)

        sources: List[DocumentSource] = []
        context_chunks: List[str] = []

        for doc_dict, score in matches:
            content = doc_dict.get("page_content", "")
            meta = doc_dict.get("metadata", {})
            context_chunks.append(content)
            sources.append(DocumentSource(
                filename=meta.get("source", "unknown"),
                role=meta.get("role", clean_role),
                snippet=content[:200] + ("..." if len(content) > 200 else ""),
                similarity_score=round(score, 4)
            ))

        # Check if any matches were found
        if not context_chunks:
            status = vector_service.get_status()
            if status.status != "ready":
                refusal = (
                    f"⚠️ Knowledge base is not built yet. Please run `POST /build_vectors` "
                    f"to index documents for the '{clean_role}' role before chatting."
                )
            else:
                refusal = f"Access denied. This information is restricted outside your {clean_role} access."

            return ChatResponse(
                response=refusal,
                role=clean_role,
                query=query,
                sources=[],
                latency_ms=round((time.time() - start_time) * 1000, 2),
                adk_agent=agent.name,
                model=settings.GEMINI_MODEL
            )

        context_str = "\n\n---\n\n".join(context_chunks)

        # 4. Multi-turn Memory History
        mem_key = f"{username}_{clean_role}" if username else clean_role
        history_str = memory_service.format_history(mem_key)

        # 5. Assemble prompt for Google ADK Agent
        user_prompt = f"""
User Role: {clean_role}
User Question: {query}

Conversation History:
{history_str}

---

<context>
{context_str}
</context>
"""

        # 6. Session setup via Google ADK SessionService
        try:
            if not session_id:
                session = await self.session_service.create_session(
                    app_name=settings.ADK_APP_NAME,
                    user_id=user_id
                )
                session_id = session.id
        except Exception:
            session_id = f"adk_sess_{int(time.time())}"

        # 7. Execute via Google ADK Runner (with fallback)
        answer: Optional[str] = None
        has_api_key = bool(settings.active_api_key)
        agent_start_t = time.time()

        with trace_span(
            f"adk.agent.{agent.name}",
            attributes={
                "adk.agent_name": agent.name,
                "adk.role": clean_role,
                "adk.session_id": session_id,
                "adk.has_api_key": has_api_key,
                "adk.model": settings.active_llm_model,
            }
        ) as agent_span:
            if has_api_key:
                try:
                    with trace_span(f"adk.runner.run_async", {"adk.model": settings.GEMINI_MODEL}):
                        user_msg = types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=user_prompt)]
                        )
                        async for event in runner.run_async(
                            user_id=user_id,
                            session_id=session_id,
                            new_message=user_msg
                        ):
                            if event.is_final_response() and event.content and event.content.parts:
                                # Extract aggregated text from parts
                                text_parts = [p.text for p in event.content.parts if hasattr(p, "text") and p.text]
                                if text_parts:
                                    answer = "\n".join(text_parts).strip()
                                    break
                except Exception as adk_exc:
                    obs_logger.warning(
                        f"Google ADK runner execution encountered: {adk_exc}. Falling back to grounded model generation.",
                        extra={"error": str(adk_exc), "agent": agent.name}
                    )

            # If ADK direct runner did not yield an answer (e.g. no key or offline)
            if not answer:
                with trace_span(
                    f"llm.grounded_generation",
                    attributes={"model": settings.active_llm_model, "mode": "offline_or_fallback"}
                ):
                    system_prompt = f"""You are {agent.name} created with the Google Agent Development Kit (ADK).
Strictly answer based ONLY on the provided <context> for role {clean_role}.
If information is missing, refuse: "Access denied. This information is restricted outside your {clean_role} access."
"""
                    answer = llm_service.generate(system_prompt=system_prompt, user_prompt=user_prompt)

            agent_duration = time.time() - agent_start_t
            agent_span.attributes["adk.duration_ms"] = round(agent_duration * 1000, 2)
            agent_span.attributes["adk.answer_length"] = len(answer or "")
            metrics.record_adk_agent_execution(
                agent_name=agent.name,
                role=clean_role,
                status="success" if answer else "empty",
                duration_sec=agent_duration
            )

        # 8. Record turn in memory
        memory_service.add_turn(mem_key, query, answer)

        latency = round((time.time() - start_time) * 1000, 2)
        return ChatResponse(
            response=answer,
            role=clean_role,
            query=query,
            sources=sources,
            latency_ms=latency,
            adk_agent=agent.name,
            model=settings.active_llm_model
        )


adk_agent_service = ADKAgentService()
