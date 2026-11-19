import time
import uuid
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.observability.context import (
    request_id_ctx,
    trace_id_ctx,
    span_id_ctx,
    user_ctx,
    role_ctx,
)
from app.observability.logger import obs_logger
from app.observability.metrics import metrics
from app.observability.tracer import trace_store, SpanNode


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    HTTP Middleware implementing the Three Pillars of Observability:
    1. Tracing: Generates/propagates X-Trace-ID and captures root HTTP spans with waterfall trees.
    2. Metrics: Records Prometheus request counters, in-flight gauges, and latency histograms.
    3. Logging: Emits structured contextual logs with correlation IDs for every request.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip health/metrics polling endpoints from polluting traces if desired, but keep metrics accurate
        path = request.url.path
        is_diagnostic = path in ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]

        # 1. Trace & Request IDs
        incoming_req_id = request.headers.get("x-request-id")
        request_id = incoming_req_id or f"req_{uuid.uuid4().hex[:12]}"
        request_id_token = request_id_ctx.set(request_id)

        incoming_trace_id = request.headers.get("x-trace-id")
        # Support W3C TraceContext traceparent: version-trace_id-parent_id-flags
        traceparent = request.headers.get("traceparent")
        if traceparent and len(traceparent.split("-")) >= 3:
            trace_id = traceparent.split("-")[1]
        else:
            trace_id = incoming_trace_id or uuid.uuid4().hex
        trace_id_token = trace_id_ctx.set(trace_id)

        # 2. Extract potential user role from query parameters or headers for correlation
        potential_role = request.query_params.get("role") or request.headers.get("x-user-role")
        if potential_role:
            role_token = role_ctx.set(potential_role.lower())
        else:
            role_token = role_ctx.set(None)

        potential_user = request.headers.get("x-username")
        if potential_user:
            user_token = user_ctx.set(potential_user)
        else:
            user_token = user_ctx.set(None)

        # 3. Start trace in memory store
        trace_rec = trace_store.start_trace(trace_id=trace_id, request_id=request_id)
        trace_rec.endpoint = f"{request.method} {path}"
        trace_rec.role = potential_role
        trace_rec.user = potential_user

        root_span_id = uuid.uuid4().hex[:16]
        span_id_token = span_id_ctx.set(root_span_id)

        root_span = SpanNode(
            span_id=root_span_id,
            name=f"HTTP {request.method} {path}",
            trace_id=trace_id,
            attributes={
                "http.method": request.method,
                "http.url": str(request.url),
                "http.path": path,
                "http.client_ip": request.client.host if request.client else "unknown",
                "http.user_agent": request.headers.get("user-agent", ""),
                "app.role": potential_role or "unspecified",
            }
        )
        trace_rec.add_span(root_span)

        # 4. Metrics & Execution Tracking
        metrics.http_requests_in_flight.inc()
        start_time = time.time()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            root_span.complete(status="OK" if status_code < 400 else "ERROR")
            trace_rec.status_code = status_code
            trace_rec.has_error = status_code >= 400

            # Inject telemetry response headers
            duration_ms = round((time.time() - start_time) * 1000, 2)
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Trace-ID"] = trace_id
            response.headers["X-Response-Time-MS"] = str(duration_ms)

            return response

        except Exception as exc:
            root_span.complete(status="ERROR", error=str(exc))
            trace_rec.has_error = True
            trace_rec.status_code = 500
            obs_logger.error(
                f"Unhandled exception during {request.method} {path}: {exc}",
                extra={"error": str(exc), "trace_id": trace_id},
                exc_info=True
            )
            raise

        finally:
            duration_sec = time.time() - start_time
            duration_ms = round(duration_sec * 1000, 2)

            metrics.http_requests_in_flight.dec()
            metrics.record_http_request(
                method=request.method,
                path=path,
                status_code=status_code,
                duration_sec=duration_sec
            )

            # Finalize trace in store
            trace_store.finish_trace(trace_id)

            # Structured HTTP access log (filter noisy diagnostic calls unless error)
            if not is_diagnostic or status_code >= 400:
                log_level = obs_logger.info if status_code < 400 else obs_logger.warning
                log_level(
                    f"{request.method} {path} -> {status_code} ({duration_ms}ms)",
                    extra={
                        "http_status": status_code,
                        "duration_ms": duration_ms,
                        "method": request.method,
                        "path": path,
                    }
                )

            # Reset context variables
            request_id_ctx.reset(request_id_token)
            trace_id_ctx.reset(trace_id_token)
            span_id_ctx.reset(span_id_token)
            role_ctx.reset(role_token)
            user_ctx.reset(user_token)
