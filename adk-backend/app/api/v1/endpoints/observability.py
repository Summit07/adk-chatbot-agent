from typing import List, Optional
from fastapi import APIRouter, Query, Response, HTTPException

from app.observability.metrics import metrics
from app.observability.logger import get_recent_logs, clear_logs
from app.observability.tracer import trace_store
from app.schemas.observability import (
    ObservabilitySummaryResponse,
    TraceSummaryItem,
    TraceDetailResponse,
    LogsResponse,
)

router = APIRouter(tags=["Observability & Telemetry"])


@router.get(
    "/metrics",
    summary="Prometheus Metrics Text Exposition",
    response_class=Response,
    responses={
        200: {
            "content": {"text/plain": {}},
            "description": "Standard Prometheus text format for scraping by Prometheus or Grafana Agent.",
        }
    },
)
def get_prometheus_metrics():
    """
    Exposes all application counters, gauges, histograms, and system metrics in standard
    Prometheus text exposition format (compatible with Prometheus server, Grafana Alloy, Datadog, etc.).
    """
    content = metrics.to_prometheus_format()
    return Response(content=content, media_type="text/plain; version=0.0.4; charset=utf-8")


@router.get(
    "/observability/metrics",
    response_model=ObservabilitySummaryResponse,
    summary="Live Telemetry & Performance Metrics Summary",
)
def get_observability_metrics():
    """
    Returns aggregated real-time operational telemetry formatted for UI dashboards:
    - HTTP throughput, latency averages, and error rates.
    - Google ADK agent executions by department role.
    - RBAC access control decisions (Allowed vs Denied).
    - Switchable vector search activity by database backend.
    - System CPU, RAM, and process memory utilization.
    """
    return metrics.to_dashboard_summary()


@router.get(
    "/observability/traces",
    response_model=List[TraceSummaryItem],
    summary="List Recent Distributed Traces",
)
def list_traces(
    limit: int = Query(50, ge=1, le=250, description="Max traces to return"),
    min_duration_ms: Optional[float] = Query(None, description="Filter traces slower than this latency"),
    has_error: Optional[bool] = Query(None, description="Filter only failed or successful traces"),
    endpoint: Optional[str] = Query(None, description="Filter traces by endpoint substring"),
):
    """
    Returns recent distributed request traces with duration, status code,
    and span counts for the trace waterfall viewer.
    """
    return trace_store.list_traces(
        limit=limit,
        min_duration_ms=min_duration_ms,
        has_error=has_error,
        endpoint=endpoint
    )


@router.get(
    "/observability/traces/{trace_id}",
    response_model=TraceDetailResponse,
    summary="Get Detailed Trace Tree and Spans",
)
def get_trace_detail(trace_id: str):
    """
    Retrieves the complete hierarchical span tree for a specific trace,
    enabling waterfall visualization from HTTP gateway to Vector DB, Google ADK, and LLM inference.
    """
    trace_data = trace_store.get_trace(trace_id)
    if not trace_data:
        raise HTTPException(status_code=404, detail=f"Trace '{trace_id}' not found or has expired from memory.")
    return trace_data


@router.get(
    "/observability/logs",
    response_model=LogsResponse,
    summary="Search Recent Structured Logs",
)
def list_logs(
    limit: int = Query(100, ge=1, le=500, description="Number of log records to return"),
    level: Optional[str] = Query(None, description="Filter by log level: DEBUG, INFO, WARNING, ERROR"),
    trace_id: Optional[str] = Query(None, description="Filter by correlation trace ID"),
    role: Optional[str] = Query(None, description="Filter by user department role"),
    search: Optional[str] = Query(None, description="Search keyword in log message or extra data"),
):
    """
    Queries recent structured log events from the in-memory circular buffer with
    correlation IDs (trace_id, request_id, role, module, line).
    """
    logs = get_recent_logs(
        limit=limit,
        level=level,
        trace_id=trace_id,
        role=role,
        search=search
    )
    return LogsResponse(total_returned=len(logs), logs=logs)


@router.post(
    "/observability/clear",
    summary="Clear Recent Traces and Logs",
)
def clear_observability_buffers():
    """Clears in-memory trace waterfall history and log buffers."""
    traces_cleared = trace_store.clear()
    logs_cleared = clear_logs()
    return {
        "status": "success",
        "message": f"Cleared {traces_cleared} traces and {logs_cleared} logs from buffer."
    }
