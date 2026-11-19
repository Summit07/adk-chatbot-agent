from typing import List, Dict, Any, Tuple
from app.core.config import settings
from app.services.vector_service import vector_service
from app.observability import trace_span, metrics, obs_logger


def retrieve_department_knowledge(query: str, role: str) -> str:
    """
    Retrieves grounded internal company knowledge chunks from the active vector store
    (PostgreSQL pgvector, ChromaDB, or FAISS) for a specific department role.

    Args:
        query: The natural language search query or user question.
        role: The department role to search within (e.g. 'finance', 'hr', 'engineering', 'marketing', 'employee', 'general', or 'c-suite').

    Returns:
        A formatted string containing relevant document excerpts and their source filenames.
    """
    with trace_span("adk.tool.retrieve_department_knowledge", {"query": query, "role": role}):
        clean_role = role.lower().strip()
        matches: List[Tuple[Dict[str, Any], float]] = vector_service.retrieve_context_for_role(
            role=clean_role,
            query=query,
            top_k=8
        )

        if not matches:
            return f"No documents found for role '{clean_role}' matching the query '{query}'."

        results = []
        for idx, (doc, score) in enumerate(matches, 1):
            content = doc.get("page_content", "").strip()
            source = doc.get("metadata", {}).get("source", "unknown")
            doc_role = doc.get("metadata", {}).get("role", clean_role)
            results.append(f"[{idx}] Source: {source} (Role: {doc_role}, Score: {round(score, 3)})\n{content}")

        return "\n\n---\n\n".join(results)


def verify_role_access(requested_department: str, user_role: str) -> str:
    """
    Verifies whether a user's role has permission to access information from a target department.

    Args:
        requested_department: The department whose information is being requested.
        user_role: The assigned role of the requesting user.

    Returns:
        A string indicating 'ALLOWED' or 'DENIED' with an explanation.
    """
    with trace_span(
        "adk.tool.verify_role_access",
        {"requested_department": requested_department, "user_role": user_role}
    ) as span:
        u_role = user_role.lower().strip()
        req_dept = requested_department.lower().strip()

        if u_role == "c-suite":
            metrics.record_rbac_decision(role=u_role, target_department=req_dept, decision="ALLOWED")
            span.attributes["rbac.decision"] = "ALLOWED"
            return f"ALLOWED: C-Suite role has universal access across all departments including '{req_dept}'."

        allowed = [r.lower().strip() for r in settings.ROLE_DATA_MAPPING.get(u_role, [])]
        if req_dept in allowed:
            metrics.record_rbac_decision(role=u_role, target_department=req_dept, decision="ALLOWED")
            span.attributes["rbac.decision"] = "ALLOWED"
            return f"ALLOWED: Role '{u_role}' is permitted to access '{req_dept}' data."

        metrics.record_rbac_decision(role=u_role, target_department=req_dept, decision="DENIED")
        span.attributes["rbac.decision"] = "DENIED"
        obs_logger.warning(
            f"RBAC Refusal: Role '{u_role}' denied access to '{req_dept}' department knowledge.",
            extra={"role": u_role, "requested_department": req_dept, "decision": "DENIED"}
        )
        return (
            f"DENIED: Access denied. Role '{u_role}' is not authorized to access '{req_dept}' data. "
            f"Permitted categories: {allowed}."
        )


def list_accessible_departments(user_role: str) -> str:
    """
    Lists all company departments and document scopes permitted for the given user role.

    Args:
        user_role: The role of the user (e.g. 'finance', 'hr', 'c-suite', 'employee').

    Returns:
        A list of permitted department scopes.
    """
    u_role = user_role.lower().strip()
    if u_role == "c-suite":
        return "Permitted departments: all (engineering, finance, hr, marketing, general)."
    allowed = settings.ROLE_DATA_MAPPING.get(u_role, ["general"])
    return f"Permitted departments for {u_role}: {', '.join(allowed)}."
