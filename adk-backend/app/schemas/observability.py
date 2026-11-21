from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class SystemTelemetrySchema(BaseModel):
    uptime_seconds: float
    process_cpu_percent: float
    process_memory_rss_bytes: int
    process_memory_rss_mb: float
    system_cpu_cores: Optional[int] = None
    system_total_memory_mb: float
    system_available_memory_mb: float
    system_memory_used_percent: float


class HttpMetricsSchema(BaseModel):
    total_requests: int
    avg_latency_ms: float
    error_rate_pct: float
    active_in_flight: int


class ADKAgentMetricsSchema(BaseModel):
    total_executions: int
    by_role: Dict[str, int]


class RBACMetricsSchema(BaseModel):
    allowed: int
    denied: int
    total_checks: int


class VectorMetricsSchema(BaseModel):
    total: int
    by_db: Dict[str, int]


class LLMMetricsSchema(BaseModel):
    total_calls: int


class RateLimitingMetricsSchema(BaseModel):
    exceeded_total: int = 0
    bans_total: int = 0
    banned_requests_blocked: int = 0


class ObservabilitySummaryResponse(BaseModel):
    system: SystemTelemetrySchema
    http: HttpMetricsSchema
    adk_agents: ADKAgentMetricsSchema
    rbac: RBACMetricsSchema
    vector_searches: VectorMetricsSchema
    llm: LLMMetricsSchema
    rate_limiting: Optional[RateLimitingMetricsSchema] = None


class SpanNodeSchema(BaseModel):
    span_id: str
    parent_span_id: Optional[str] = None
    name: str
    start_time: float
    end_time: Optional[float] = None
    duration_ms: float
    status: str
    error_message: Optional[str] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)
    children: List["SpanNodeSchema"] = Field(default_factory=list)


class TraceSummaryItem(BaseModel):
    trace_id: str
    request_id: Optional[str] = None
    endpoint: str
    start_time: float
    duration_ms: float
    status_code: int
    has_error: bool
    user: Optional[str] = None
    role: Optional[str] = None
    span_count: int


class TraceDetailResponse(BaseModel):
    trace_id: str
    request_id: Optional[str] = None
    endpoint: str
    start_time: float
    duration_ms: float
    status_code: int
    has_error: bool
    user: Optional[str] = None
    role: Optional[str] = None
    span_count: int
    root_span: Optional[SpanNodeSchema] = None


class LogEntrySchema(BaseModel):
    timestamp: str
    level: str
    logger: str
    message: str
    request_id: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    user: Optional[str] = None
    role: Optional[str] = None
    module: Optional[str] = None
    line: Optional[int] = None
    extra: Optional[Dict[str, Any]] = None
    exception: Optional[str] = None


class LogsResponse(BaseModel):
    total_returned: int
    logs: List[LogEntrySchema]
