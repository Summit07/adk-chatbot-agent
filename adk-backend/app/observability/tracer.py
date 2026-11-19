import time
import uuid
import threading
from typing import Dict, Any, List, Optional
from collections import deque
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import Status, StatusCode

from app.observability.context import (
    trace_id_ctx,
    span_id_ctx,
    request_id_ctx,
    user_ctx,
    role_ctx,
)
from app.observability.logger import obs_logger

# -----------------------------------------------------------------------------
# 1. OpenTelemetry Global Tracer Setup
# -----------------------------------------------------------------------------

resource = Resource.create({"service.name": "itcellbot-adk-service", "service.version": "2.5.0"})
tracer_provider = TracerProvider(resource=resource)
trace.set_tracer_provider(tracer_provider)
otel_tracer = trace.get_tracer("itcellbot.tracer", "2.5.0")

# -----------------------------------------------------------------------------
# 2. In-Memory Trace Waterfall Storage
# -----------------------------------------------------------------------------

MAX_TRACES_STORED = 250


class SpanNode:
    """Represents an execution span in a distributed trace tree."""

    def __init__(
        self,
        span_id: str,
        name: str,
        trace_id: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None,
        start_time: Optional[float] = None
    ):
        self.span_id = span_id
        self.name = name
        self.trace_id = trace_id
        self.parent_span_id = parent_span_id
        self.attributes = attributes or {}
        self.start_time = start_time or time.time()
        self.end_time: Optional[float] = None
        self.duration_ms: float = 0.0
        self.status: str = "OK"
        self.error_message: Optional[str] = None
        self.children: List["SpanNode"] = []

    def complete(self, status: str = "OK", error: Optional[str] = None):
        self.end_time = time.time()
        self.duration_ms = round((self.end_time - self.start_time) * 1000, 2)
        self.status = status
        self.error_message = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "error_message": self.error_message,
            "attributes": self.attributes,
            "children": [c.to_dict() for c in self.children],
        }


class TraceRecord:
    """Represents a full end-to-end trace with root span and metadata."""

    def __init__(self, trace_id: str, request_id: Optional[str] = None):
        self.trace_id = trace_id
        self.request_id = request_id or trace_id
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.total_duration_ms: float = 0.0
        self.root_span: Optional[SpanNode] = None
        self.user: Optional[str] = None
        self.role: Optional[str] = None
        self.endpoint: Optional[str] = None
        self.status_code: int = 200
        self.has_error: bool = False
        self.spans_by_id: Dict[str, SpanNode] = {}

    def add_span(self, span: SpanNode):
        self.spans_by_id[span.span_id] = span
        if not self.root_span and not span.parent_span_id:
            self.root_span = span
        elif span.parent_span_id and span.parent_span_id in self.spans_by_id:
            parent = self.spans_by_id[span.parent_span_id]
            parent.children.append(span)

    def finalize(self):
        self.end_time = time.time()
        self.total_duration_ms = round((self.end_time - self.start_time) * 1000, 2)
        if self.root_span and self.root_span.duration_ms > 0:
            self.total_duration_ms = self.root_span.duration_ms

    def to_summary(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "request_id": self.request_id,
            "endpoint": self.endpoint or (self.root_span.name if self.root_span else "unknown"),
            "start_time": self.start_time,
            "duration_ms": self.total_duration_ms,
            "status_code": self.status_code,
            "has_error": self.has_error,
            "user": self.user,
            "role": self.role,
            "span_count": len(self.spans_by_id),
        }

    def to_dict(self) -> Dict[str, Any]:
        summary = self.to_summary()
        summary["root_span"] = self.root_span.to_dict() if self.root_span else None
        return summary


class TraceMemoryStore:
    """Thread-safe store for recent traces enabling real-time UI waterfall inspection."""

    def __init__(self, max_traces: int = MAX_TRACES_STORED):
        self._traces: deque = deque(maxlen=max_traces)
        self._active_traces: Dict[str, TraceRecord] = {}
        self._lock = threading.Lock()

    def start_trace(self, trace_id: str, request_id: Optional[str] = None) -> TraceRecord:
        record = TraceRecord(trace_id=trace_id, request_id=request_id)
        with self._lock:
            self._active_traces[trace_id] = record
        return record

    def get_or_create_trace(self, trace_id: str) -> TraceRecord:
        with self._lock:
            if trace_id in self._active_traces:
                return self._active_traces[trace_id]
            record = TraceRecord(trace_id=trace_id)
            self._active_traces[trace_id] = record
            return record

    def finish_trace(self, trace_id: str):
        with self._lock:
            if trace_id in self._active_traces:
                record = self._active_traces.pop(trace_id)
                record.finalize()
                self._traces.append(record)

    def get_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            if trace_id in self._active_traces:
                return self._active_traces[trace_id].to_dict()
            for t in self._traces:
                if t.trace_id == trace_id:
                    return t.to_dict()
        return None

    def list_traces(
        self,
        limit: int = 50,
        min_duration_ms: Optional[float] = None,
        has_error: Optional[bool] = None,
        endpoint: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with self._lock:
            traces_list = list(self._traces)

        traces_list.reverse()
        result = []
        for t in traces_list:
            if min_duration_ms is not None and t.total_duration_ms < min_duration_ms:
                continue
            if has_error is not None and t.has_error != has_error:
                continue
            if endpoint and endpoint.lower() not in (t.endpoint or "").lower():
                continue
            result.append(t.to_summary())
            if len(result) >= limit:
                break
        return result

    def clear(self) -> int:
        with self._lock:
            cnt = len(self._traces)
            self._traces.clear()
            self._active_traces.clear()
            return cnt


trace_store = TraceMemoryStore()


# -----------------------------------------------------------------------------
# 3. Context Manager for Automatic Span Instrumentation
# -----------------------------------------------------------------------------

@contextmanager
def trace_span(name: str, attributes: Optional[Dict[str, Any]] = None):
    """
    Context manager that starts an OpenTelemetry span and records a span node
    in the in-memory trace tree with timing, status, and metadata.
    """
    current_trace_id = trace_id_ctx.get()
    if not current_trace_id:
        current_trace_id = uuid.uuid4().hex
        trace_id_ctx.set(current_trace_id)

    parent_span_id = span_id_ctx.get()
    span_id = uuid.uuid4().hex[:16]
    prev_span_id_token = span_id_ctx.set(span_id)

    span_node = SpanNode(
        span_id=span_id,
        name=name,
        trace_id=current_trace_id,
        parent_span_id=parent_span_id,
        attributes=attributes or {}
    )

    trace_rec = trace_store.get_or_create_trace(current_trace_id)
    trace_rec.add_span(span_node)

    # OpenTelemetry Span
    with otel_tracer.start_as_current_span(name) as otel_span:
        if attributes:
            for k, v in attributes.items():
                if isinstance(v, (str, bool, int, float)):
                    otel_span.set_attribute(k, v)
                else:
                    otel_span.set_attribute(k, str(v))

        start_t = time.time()
        try:
            yield span_node
            span_node.complete(status="OK")
            otel_span.set_status(Status(StatusCode.OK))
        except Exception as exc:
            span_node.complete(status="ERROR", error=str(exc))
            trace_rec.has_error = True
            otel_span.set_status(Status(StatusCode.ERROR, description=str(exc)))
            otel_span.record_exception(exc)
            obs_logger.error(f"Error in span '{name}': {exc}", extra={"span_id": span_id, "name": name})
            raise
        finally:
            span_id_ctx.reset(prev_span_id_token)
