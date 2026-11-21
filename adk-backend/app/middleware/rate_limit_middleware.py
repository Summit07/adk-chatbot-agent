from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.services.rate_limiter import rate_limiter
from app.observability.metrics import metrics
from app.observability.logger import obs_logger


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware applying Redis-backed rate limiting & IP banning:
    
    1. Auth Routes (/login, /register, etc.):
       - Limit: 3 req/sec -> Ban for 1 hour (3600 seconds)
       
    2. Overall Other Routes (/rag_chat, /documents, /adk, etc.):
       - Limit: 5 req/sec burst and 250 req/min -> Ban for 30 minutes (1800 seconds)
    """

    EXEMPT_PATHS = {
        "/docs",
        "/redoc",
        "/openapi.json",
        "/favicon.ico",
        "/rate_limit/unban",
        "/api/v1/rate_limit/unban",
        "/rate_limit/reset",
        "/api/v1/rate_limit/reset",
        "/rate_limit/status",
        "/api/v1/rate_limit/status",
    }

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # Allow documentation & admin unban/status to bypass rate limiter
        if path in self.EXEMPT_PATHS:
            return await call_next(request)

        # Check rate limit and ban status
        result = rate_limiter.check_rate_limit(request)

        if not result.allowed:
            # Record metrics
            metrics.record_rate_limit_exceeded(result.route_type, result.client_ip)
            metrics.record_rate_limit_ban(result.route_type, result.ban_duration_seconds)
            metrics.record_banned_request(result.route_type)

            obs_logger.warning(
                f"[RateLimit 429] Blocked {request.method} {path} from IP {result.client_ip}: {result.reason}"
            )

            return JSONResponse(
                status_code=429,
                content={
                    "detail": result.reason,
                    "error": "rate_limit_banned",
                    "route_type": result.route_type,
                    "limit": result.limit,
                    "current_count": result.current_count,
                    "ban_duration_seconds": result.ban_duration_seconds,
                    "retry_after_seconds": result.retry_after_seconds,
                    "client_ip": result.client_ip
                },
                headers={
                    "Retry-After": str(result.retry_after_seconds),
                    "X-RateLimit-Limit": str(result.limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Banned": "true",
                    "X-RateLimit-Ban-Duration": str(result.ban_duration_seconds),
                }
            )

        # Proceed with request
        response = await call_next(request)

        # Add informational rate limit headers
        remaining = max(0, result.limit - result.current_count)
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Banned"] = "false"

        return response
