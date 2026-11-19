import contextvars
from typing import Optional

# Context variables for correlation across asynchronous tasks
request_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("request_id", default=None)
trace_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("trace_id", default=None)
span_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("span_id", default=None)
user_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_user", default=None)
role_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_role", default=None)
