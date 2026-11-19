from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ADKToolInfo(BaseModel):
    name: str = Field(..., description="Tool function name")
    description: str = Field(..., description="Tool description")


class ADKAgentInfo(BaseModel):
    name: str = Field(..., description="Agent name identifier")
    model: str = Field(..., description="Configured Gemini model")
    description: str = Field(..., description="Agent role description")
    tools: List[str] = Field(default=[], description="List of tools attached to this agent")
    sub_agents: List[str] = Field(default=[], description="List of sub-agents orchestrated by this agent")


class ADKAgentsListResponse(BaseModel):
    root_agent: str = Field(..., description="Name of the root coordinator agent")
    active_model: str = Field(..., description="Primary Gemini model name")
    session_backend: str = Field(default="InMemorySessionService", description="ADK session management backend")
    agents: List[ADKAgentInfo] = Field(default=[], description="All registered ADK agents")


class ADKChatRequest(BaseModel):
    message: str = Field(..., example="What are the finance revenue highlights?", description="User query message")
    role: str = Field(default="finance", example="finance", description="Department role context")
    session_id: Optional[str] = Field(default=None, description="Optional existing ADK session ID")
    top_k: int = Field(default=10, description="Top document matches to retrieve")


class ADKChatResponse(BaseModel):
    response: str = Field(..., description="Agent response")
    agent_name: str = Field(..., description="Google ADK agent that answered")
    session_id: str = Field(..., description="ADK Session ID for multi-turn conversations")
    role: str = Field(..., description="Role context")
    tools_called: List[str] = Field(default=[], description="Tools invoked during execution")
    latency_ms: float = Field(..., description="Execution latency in milliseconds")
