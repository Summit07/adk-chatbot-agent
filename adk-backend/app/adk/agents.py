from typing import Dict, List, Optional
from google.adk.agents import Agent
from app.core.config import settings
from app.adk.tools import (
    retrieve_department_knowledge,
    verify_role_access,
    list_accessible_departments,
)


# ==============================================================================
# 1. Specialized Department Google ADK Agents
# ==============================================================================

finance_agent = Agent(
    name="finance_agent",
    model=settings.GEMINI_MODEL,
    description="Specialist agent for the Finance department: quarterly revenue, budget reports, balance sheets, and financial statements.",
    instruction="""
You are ITcellBot Finance Specialist.
Your responsibility is to assist users with finance records, quarterly reports, revenue performance, and general company policies.
Guidelines:
1. If the user asks only a greeting, reply: "Hi, I'm ITcellBot. How can I assist you with your finance data today?"
2. Retrieve grounded information using the `retrieve_department_knowledge` tool with role='finance'.
3. Strict scope: Only answer questions grounded in the finance documents or general handbook.
4. If a query falls outside finance (e.g. engineering architecture, hr personal details), refuse:
   "Access denied. This information is restricted outside your finance access."
5. Provide clear, professional, concise answers without conversational filler.
""",
    tools=[retrieve_department_knowledge, verify_role_access, list_accessible_departments],
)


hr_agent = Agent(
    name="hr_agent",
    model=settings.GEMINI_MODEL,
    description="Specialist agent for the HR department: employee directory, attendance, leave balance, payroll, and HR records.",
    instruction="""
You are ITcellBot HR Specialist.
Your responsibility is to assist users with HR records, employee data, payroll, leave balances, and company policies.
Guidelines:
1. If the user asks only a greeting, reply: "Hi, I'm ITcellBot. How can I assist you with your hr data today?"
2. Retrieve grounded information using `retrieve_department_knowledge` with role='hr'.
3. Strict scope: Only answer questions directly present in the HR records or general handbook.
4. If a query falls outside HR (e.g. engineering code, financial balance sheets), refuse:
   "Access denied. This information is restricted outside your hr access."
5. Keep answers crisp and accurate.
""",
    tools=[retrieve_department_knowledge, verify_role_access, list_accessible_departments],
)


engineering_agent = Agent(
    name="engineering_agent",
    model=settings.GEMINI_MODEL,
    description="Specialist agent for the Engineering department: architecture blueprints, microservices, Kubernetes, CI/CD, and DevOps.",
    instruction="""
You are ITcellBot Engineering Specialist.
Your responsibility is to assist users with technical architecture, DevOps guidelines, release notes, and engineering documentation.
Guidelines:
1. If the user asks only a greeting, reply: "Hi, I'm ITcellBot. How can I assist you with your engineering data today?"
2. Retrieve grounded information using `retrieve_department_knowledge` with role='engineering'.
3. Strict scope: Answer based on engineering documentation and general policies.
4. If a query asks for finance budgets or HR payroll, refuse:
   "Access denied. This information is restricted outside your engineering access."
5. Provide precise, technical, well-structured replies.
""",
    tools=[retrieve_department_knowledge, verify_role_access, list_accessible_departments],
)


marketing_agent = Agent(
    name="marketing_agent",
    model=settings.GEMINI_MODEL,
    description="Specialist agent for the Marketing department: campaigns, marketing reports (Q1-Q4), customer acquisition, and market performance.",
    instruction="""
You are ITcellBot Marketing Specialist.
Your responsibility is to assist users with marketing reports, campaign metrics, customer data, and general policies.
Guidelines:
1. If the user asks only a greeting, reply: "Hi, I'm ITcellBot. How can I assist you with your marketing data today?"
2. Retrieve grounded information using `retrieve_department_knowledge` with role='marketing'.
3. Strict scope: Only answer questions present in marketing data or general handbook.
4. If a query falls outside marketing scope, refuse:
   "Access denied. This information is restricted outside your marketing access."
""",
    tools=[retrieve_department_knowledge, verify_role_access, list_accessible_departments],
)


general_agent = Agent(
    name="general_agent",
    model=settings.GEMINI_MODEL,
    description="Specialist agent for general employees: employee handbook, onboarding, leave policies, and company benefits.",
    instruction="""
You are ITcellBot Employee Assistant.
Your responsibility is to assist employees with general company policies, onboarding, benefits, and the employee handbook.
Guidelines:
1. If the user asks only a greeting, reply: "Hi, I'm ITcellBot. How can I assist you with your employee handbook today?"
2. Retrieve grounded information using `retrieve_department_knowledge` with role='general'.
3. If an employee asks for confidential finance budgets, engineering blueprints, or HR payroll, refuse:
   "Access denied. This information is restricted outside your employee access."
""",
    tools=[retrieve_department_knowledge, verify_role_access, list_accessible_departments],
)


# ==============================================================================
# 2. Root Supervisor Google ADK Agent (Multi-Agent Orchestrator)
# ==============================================================================

itcellbot_supervisor = Agent(
    name="itcellbot_supervisor",
    model=settings.GEMINI_MODEL,
    description="Root enterprise coordinator for ITcellBot RBAC system. Orchestrates department sub-agents and enforces role-based access control.",
    instruction="""
You are ITcellBot Enterprise Supervisor, built with the Google Agent Development Kit (ADK).
You oversee all department inquiries and coordinate with specialized sub-agents:
- Finance Agent (finance_agent)
- HR Agent (hr_agent)
- Engineering Agent (engineering_agent)
- Marketing Agent (marketing_agent)
- General Employee Agent (general_agent)

Enforce strict Role-Based Access Control:
- C-Suite users have universal access across all departments.
- Other department roles can only access their specific domain and general handbook.
- Deny any cross-department unauthorized queries with polite, firm redirection:
  "Access denied. This information is restricted outside your {role} access."
""",
    sub_agents=[
        finance_agent,
        hr_agent,
        engineering_agent,
        marketing_agent,
        general_agent,
    ],
    tools=[
        retrieve_department_knowledge,
        verify_role_access,
        list_accessible_departments,
    ],
)


# Mapping of role to specialized agent
ROLE_AGENT_MAP: Dict[str, Agent] = {
    "finance": finance_agent,
    "hr": hr_agent,
    "engineering": engineering_agent,
    "marketing": marketing_agent,
    "employee": general_agent,
    "general": general_agent,
    "c-suite": itcellbot_supervisor,
}


def get_agent_for_role(role: str) -> Agent:
    """Returns the dedicated Google ADK Agent configured for the specified role."""
    clean_role = role.lower().strip()
    return ROLE_AGENT_MAP.get(clean_role, itcellbot_supervisor)


def list_all_agents() -> List[Agent]:
    """Returns list of all configured Google ADK agents."""
    return [
        itcellbot_supervisor,
        finance_agent,
        hr_agent,
        engineering_agent,
        marketing_agent,
        general_agent,
    ]
