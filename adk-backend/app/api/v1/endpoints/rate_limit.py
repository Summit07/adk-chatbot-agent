from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.services.rate_limiter import rate_limiter

router = APIRouter(prefix="", tags=["Rate Limiting & Redis Protection"])


class UnbanRequest(BaseModel):
    ip: str = Field(..., example="127.0.0.1", description="Client IP address to unban")


@router.get(
    "/rate_limit/status",
    summary="Get Rate Limiter & Ban Status",
    description="Inspect Redis rate limiting status, configured thresholds, active IP bans, and TTLs."
)
async def get_rate_limit_status():
    return rate_limiter.get_status()


@router.post(
    "/rate_limit/unban",
    summary="Unban Client IP",
    description="Manually removes any active auth or general rate limit bans for a specific IP."
)
async def unban_ip(payload: UnbanRequest):
    if not payload.ip:
        raise HTTPException(status_code=400, detail="Missing IP address to unban.")
    return rate_limiter.unban_ip(payload.ip)


@router.post(
    "/rate_limit/reset",
    summary="Reset All Rate Limits & Bans",
    description="Clears all active rate limit window counters and ban keys."
)
async def reset_rate_limits():
    return rate_limiter.reset_all()
