import time
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.adk.agents import list_all_agents, get_agent_for_role, itcellbot_supervisor
from app.schemas.adk import (
    ADKAgentInfo,
    ADKAgentsListResponse,
    ADKChatRequest,
    ADKChatResponse,
)
from app.services.adk_agent_service import adk_agent_service
from app.api.deps import get_optional_user

router = APIRouter(prefix="/adk", tags=["Google Agent Development Kit (ADK)"])


@router.get(
    "/agents",
    summary="List all Google ADK Agents",
    response_model=ADKAgentsListResponse,
    description="Inspects all configured Google Agent Development Kit (ADK) agents, their models, attached tools, and subagents."
)
def get_adk_agents():
    agents_info: List[ADKAgentInfo] = []
    for agent in list_all_agents():
        tool_names = [getattr(t, "__name__", str(t)) for t in (agent.tools or [])]
        sub_agent_names = [sub.name for sub in (agent.sub_agents or [])]
        agents_info.append(ADKAgentInfo(
            name=agent.name,
            model=str(agent.model or settings.GEMINI_MODEL),
            description=agent.description or "",
            tools=tool_names,
            sub_agents=sub_agent_names
        ))

    return ADKAgentsListResponse(
        root_agent=itcellbot_supervisor.name,
        active_model=settings.GEMINI_MODEL,
        session_backend="InMemorySessionService",
        agents=agents_info
    )


@router.post(
    "/chat",
    summary="Direct Google ADK Agent Invocation",
    response_model=ADKChatResponse,
    description="Invokes the Google ADK Agent directly with session tracking, returning execution metadata and tool activity."
)
async def adk_chat_endpoint(
    req: ADKChatRequest,
    current_user: Optional[dict] = Depends(get_optional_user)
):
    start = time.time()
    username = current_user.get("username") if current_user else None

    chat_resp = await adk_agent_service.run_chat(
        query=req.message,
        role=req.role,
        top_k=req.top_k,
        username=username,
        session_id=req.session_id
    )

    tools_called = ["retrieve_department_knowledge"] if chat_resp.sources else []
    latency = round((time.time() - start) * 1000, 2)

    return ADKChatResponse(
        response=chat_resp.response,
        agent_name=chat_resp.adk_agent or "itcellbot_supervisor",
        session_id=req.session_id or f"sess_{int(time.time())}",
        role=req.role,
        tools_called=tools_called,
        latency_ms=latency
    )
