import time
import uuid
import threading
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from fastapi import Request

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from app.core.config import settings
from app.observability.logger import obs_logger


@dataclass
class RateLimitResult:
    allowed: bool
    is_banned: bool
    route_type: str  # "auth" or "general"
    current_count: int
    limit: int
    ban_duration_seconds: int
    retry_after_seconds: int
    client_ip: str
    reason: Optional[str] = None


class RedisRateLimiter:
    """
    Redis-backed Rate Limiter & IP Ban Engine with automatic in-memory fallback.
    Uses exact Sliding Window tracking for accurate rate enforcement:
    
    1. Auth Routes (/login, /register, etc.):
       - Limit: 3 req/sec
       - Exceed action: BAN FOR 1 HOUR (3,600 seconds)
       
    2. Overall Other Routes (/rag_chat, /documents, /adk, etc.):
       - Burst Limit: 5 req/sec (never exceed 5 req/sec)
       - Sustained Limit: 250 req/min
       - Exceed action: BAN FOR 30 MINUTES (1,800 seconds)
    """

    AUTH_ROUTE_EXACT = {
        "/login", "/register", "/logout", "/me", "/get_user_status", "/protected", "/users",
        "/api/v1/login", "/api/v1/register", "/api/v1/logout", "/api/v1/me",
        "/api/v1/get_user_status", "/api/v1/protected", "/api/v1/users"
    }

    def __init__(self):
        self._redis_client: Optional[Any] = None
        self._is_redis_connected = False
        self._lock = threading.Lock()

        # In-memory sliding window fallback structures
        self._mem_bans: Dict[str, float] = {}  # ban_key -> expire_timestamp
        self._mem_windows: Dict[str, List[float]] = {}  # rate_key -> [timestamps]

        self._init_redis()

    def _init_redis(self):
        """Attempts to connect to Redis with short timeouts for fast fallback."""
        if not REDIS_AVAILABLE:
            obs_logger.warning("Redis Python package not installed. Using in-memory rate limiting fallback.")
            self._is_redis_connected = False
            return

        try:
            if settings.REDIS_URL:
                client = redis.Redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=0.5,
                    socket_timeout=0.5
                )
            else:
                client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    db=settings.REDIS_DB,
                    password=settings.REDIS_PASSWORD,
                    decode_responses=True,
                    socket_connect_timeout=0.5,
                    socket_timeout=0.5
                )

            client.ping()
            self._redis_client = client
            self._is_redis_connected = True
            obs_logger.info(f"✅ Redis Rate Limiter connected to {settings.REDIS_HOST}:{settings.REDIS_PORT} (DB {settings.REDIS_DB})")
        except Exception as e:
            self._redis_client = None
            self._is_redis_connected = False
            obs_logger.warning(
                f"Redis connection failed ({e}). Operating in thread-safe in-memory rate limiting fallback mode."
            )

    @property
    def is_connected(self) -> bool:
        if self._is_redis_connected and self._redis_client is not None:
            try:
                self._redis_client.ping()
                return True
            except Exception:
                self._is_redis_connected = False
        return False

    @staticmethod
    def get_client_ip(request: Request) -> str:
        """Extracts client IP, prioritizing Cloudflare / reverse proxy headers."""
        cf_ip = request.headers.get("cf-connecting-ip")
        if cf_ip:
            return cf_ip.strip()

        xff = request.headers.get("x-forwarded-for")
        if xff:
            parts = xff.split(",")
            if parts:
                return parts[0].strip()

        x_real_ip = request.headers.get("x-real-ip")
        if x_real_ip:
            return x_real_ip.strip()

        if request.client and request.client.host:
            return request.client.host.strip()

        return "127.0.0.1"

    def is_auth_route(self, path: str) -> bool:
        """Determines if the requested endpoint belongs to the Auth domain."""
        normalized = path.rstrip("/")
        if not normalized:
            normalized = "/"
        if normalized in self.AUTH_ROUTE_EXACT:
            return True
        if normalized.startswith("/api/v1/auth") or normalized.startswith("/auth"):
            return True
        return False

    def check_rate_limit(self, request: Request) -> RateLimitResult:
        """
        Evaluates the incoming request against Redis or in-memory sliding window rate limits.
        """
        if not settings.RATE_LIMIT_ENABLED:
            return RateLimitResult(
                allowed=True,
                is_banned=False,
                route_type="general",
                current_count=0,
                limit=999999,
                ban_duration_seconds=0,
                retry_after_seconds=0,
                client_ip="disabled"
            )

        client_ip = self.get_client_ip(request)
        path = request.url.path
        is_auth = self.is_auth_route(path)
        route_type = "auth" if is_auth else "general"

        now = time.time()

        # -------------------------------------------------------------
        # 1. AUTH ROUTE: 3 req/sec -> Ban for 1 hour (3600s)
        # -------------------------------------------------------------
        if is_auth:
            ban_key = f"ban:auth:{client_ip}"
            ban_duration = settings.AUTH_BAN_DURATION_SEC  # 3600
            limit = settings.AUTH_RATE_LIMIT_PER_SEC       # 3
            rate_key = f"rate:auth:{client_ip}"

            # Check active ban
            is_banned, remaining_ttl = self._check_ban(ban_key)
            if is_banned:
                return RateLimitResult(
                    allowed=False,
                    is_banned=True,
                    route_type="auth",
                    current_count=limit + 1,
                    limit=limit,
                    ban_duration_seconds=ban_duration,
                    retry_after_seconds=remaining_ttl,
                    client_ip=client_ip,
                    reason=f"IP {client_ip} is banned from auth endpoints for exceeding {limit} req/sec limit. Ban expires in {remaining_ttl}s."
                )

            # Check sliding window (1.0 second)
            count = self._record_and_count_sliding(rate_key, window_sec=1.0, now=now)
            if count > limit:
                # Trigger 1-hour ban
                self._set_ban(ban_key, ban_duration, reason=f"Exceeded auth rate limit of {limit} req/sec")
                obs_logger.warning(
                    f"🚫 RATE LIMIT BAN: IP '{client_ip}' made {count} req/sec on auth route '{path}'. Banned for 1 hour ({ban_duration}s)."
                )
                return RateLimitResult(
                    allowed=False,
                    is_banned=True,
                    route_type="auth",
                    current_count=count,
                    limit=limit,
                    ban_duration_seconds=ban_duration,
                    retry_after_seconds=ban_duration,
                    client_ip=client_ip,
                    reason=f"Auth rate limit exceeded ({count}/{limit} req/sec). You are banned from authentication endpoints for 1 hour."
                )

            return RateLimitResult(
                allowed=True,
                is_banned=False,
                route_type="auth",
                current_count=count,
                limit=limit,
                ban_duration_seconds=ban_duration,
                retry_after_seconds=0,
                client_ip=client_ip
            )

        # -------------------------------------------------------------
        # 2. OVERALL OTHER ROUTES: 5 req/sec burst & 250 req/min -> Ban for 30 minutes (1800s)
        # -------------------------------------------------------------
        else:
            ban_key = f"ban:general:{client_ip}"
            ban_duration = settings.GENERAL_BAN_DURATION_SEC  # 1800
            limit_sec = settings.GENERAL_RATE_LIMIT_PER_SEC   # 5
            limit_min = settings.GENERAL_RATE_LIMIT_PER_MIN   # 250
            sec_rate_key = f"rate:general:sec:{client_ip}"
            min_rate_key = f"rate:general:min:{client_ip}"

            # Check active ban
            is_banned, remaining_ttl = self._check_ban(ban_key)
            if is_banned:
                return RateLimitResult(
                    allowed=False,
                    is_banned=True,
                    route_type="general",
                    current_count=limit_sec + 1,
                    limit=limit_sec,
                    ban_duration_seconds=ban_duration,
                    retry_after_seconds=remaining_ttl,
                    client_ip=client_ip,
                    reason=f"IP {client_ip} is banned from general endpoints for exceeding rate limits. Ban expires in {remaining_ttl}s."
                )

            # Check 1.0 second burst sliding window
            sec_count = self._record_and_count_sliding(sec_rate_key, window_sec=1.0, now=now)
            if sec_count > limit_sec:
                self._set_ban(ban_key, ban_duration, reason=f"Exceeded burst rate limit of {limit_sec} req/sec")
                obs_logger.warning(
                    f"🚫 RATE LIMIT BAN: IP '{client_ip}' made {sec_count} req/sec on route '{path}' (limit: {limit_sec}/sec). Banned for 30 minutes ({ban_duration}s)."
                )
                return RateLimitResult(
                    allowed=False,
                    is_banned=True,
                    route_type="general",
                    current_count=sec_count,
                    limit=limit_sec,
                    ban_duration_seconds=ban_duration,
                    retry_after_seconds=ban_duration,
                    client_ip=client_ip,
                    reason=f"Burst rate limit exceeded ({sec_count}/{limit_sec} req/sec). You are banned from all endpoints for 30 minutes."
                )

            # Check 60.0 second sustained sliding window
            min_count = self._record_and_count_sliding(min_rate_key, window_sec=60.0, now=now)
            if min_count > limit_min:
                self._set_ban(ban_key, ban_duration, reason=f"Exceeded sustained rate limit of {limit_min} req/min")
                obs_logger.warning(
                    f"🚫 RATE LIMIT BAN: IP '{client_ip}' made {min_count} req/min on route '{path}' (limit: {limit_min}/min). Banned for 30 minutes ({ban_duration}s)."
                )
                return RateLimitResult(
                    allowed=False,
                    is_banned=True,
                    route_type="general",
                    current_count=min_count,
                    limit=limit_min,
                    ban_duration_seconds=ban_duration,
                    retry_after_seconds=ban_duration,
                    client_ip=client_ip,
                    reason=f"Sustained rate limit exceeded ({min_count}/{limit_min} req/min). You are banned from all endpoints for 30 minutes."
                )

            return RateLimitResult(
                allowed=True,
                is_banned=False,
                route_type="general",
                current_count=sec_count,
                limit=limit_sec,
                ban_duration_seconds=ban_duration,
                retry_after_seconds=0,
                client_ip=client_ip
            )

    # -------------------------------------------------------------
    # Sliding Window & Ban Storage (Redis ZSET with In-Memory Deque)
    # -------------------------------------------------------------

    def _record_and_count_sliding(self, key: str, window_sec: float, now: float) -> int:
        """
        Inserts current timestamp into sliding window and returns total request count
        within the past `window_sec` seconds.
        """
        # Try Redis ZSET
        if self._is_redis_connected and self._redis_client:
            try:
                member = f"{now:.6f}:{uuid.uuid4().hex[:6]}"
                pipe = self._redis_client.pipeline()
                # Remove timestamps older than window
                pipe.zremrangebyscore(key, 0, now - window_sec)
                # Add current request
                pipe.zadd(key, {member: now})
                # Count elements in window
                pipe.zcard(key)
                # Expire key after 2x window
                pipe.expire(key, max(5, int(window_sec * 2)))
                results = pipe.execute()
                return int(results[2])
            except Exception as e:
                obs_logger.debug(f"Redis zset error ({e}), switching to in-memory fallback")
                self._is_redis_connected = False

        # In-memory sliding window fallback
        with self._lock:
            timestamps = self._mem_windows.get(key, [])
            cutoff = now - window_sec
            # Filter in-place to keep within window
            timestamps = [t for t in timestamps if t > cutoff]
            timestamps.append(now)
            self._mem_windows[key] = timestamps
            return len(timestamps)

    def _check_ban(self, ban_key: str) -> Tuple[bool, int]:
        """Checks if a ban key exists and returns (is_banned, remaining_ttl)."""
        if self._is_redis_connected and self._redis_client:
            try:
                ttl = self._redis_client.ttl(ban_key)
                if ttl and ttl > 0:
                    return True, int(ttl)
                elif ttl == -1:
                    self._redis_client.expire(ban_key, 3600)
                    return True, 3600
                return False, 0
            except Exception as e:
                obs_logger.debug(f"Redis check_ban error ({e}), falling back to memory")
                self._is_redis_connected = False

        # In-memory fallback
        now = time.time()
        with self._lock:
            expire_at = self._mem_bans.get(ban_key)
            if expire_at and expire_at > now:
                return True, int(expire_at - now)
            elif expire_at:
                del self._mem_bans[ban_key]
            return False, 0

    def _set_ban(self, ban_key: str, duration_sec: int, reason: str = ""):
        """Sets a ban key with specified TTL in Redis and memory."""
        now = time.time()
        with self._lock:
            self._mem_bans[ban_key] = now + duration_sec

        if self._is_redis_connected and self._redis_client:
            try:
                self._redis_client.set(ban_key, reason or "banned", ex=duration_sec)
            except Exception as e:
                obs_logger.debug(f"Redis set_ban error: {e}")
                self._is_redis_connected = False

    def unban_ip(self, ip: str) -> Dict[str, Any]:
        """Manually unbans an IP address from both auth and general bans."""
        clean_ip = ip.strip()
        auth_ban_key = f"ban:auth:{clean_ip}"
        gen_ban_key = f"ban:general:{clean_ip}"
        unbanned_keys = []

        with self._lock:
            if auth_ban_key in self._mem_bans:
                del self._mem_bans[auth_ban_key]
                unbanned_keys.append("auth")
            if gen_ban_key in self._mem_bans:
                del self._mem_bans[gen_ban_key]
                unbanned_keys.append("general")
            # Also clear sliding window keys for clean slate
            self._mem_windows.pop(f"rate:auth:{clean_ip}", None)
            self._mem_windows.pop(f"rate:general:sec:{clean_ip}", None)
            self._mem_windows.pop(f"rate:general:min:{clean_ip}", None)

        if self._is_redis_connected and self._redis_client:
            try:
                if self._redis_client.delete(auth_ban_key) and "auth" not in unbanned_keys:
                    unbanned_keys.append("auth")
                if self._redis_client.delete(gen_ban_key) and "general" not in unbanned_keys:
                    unbanned_keys.append("general")
                self._redis_client.delete(f"rate:auth:{clean_ip}")
                self._redis_client.delete(f"rate:general:sec:{clean_ip}")
                self._redis_client.delete(f"rate:general:min:{clean_ip}")
            except Exception as e:
                obs_logger.debug(f"Redis unban error: {e}")

        obs_logger.info(f"Unbanned IP '{clean_ip}' (scopes: {unbanned_keys or 'none active'})")
        return {
            "ip": clean_ip,
            "unbanned": bool(unbanned_keys),
            "scopes": unbanned_keys
        }

    def get_status(self) -> Dict[str, Any]:
        """Returns rate limiter operational health, mode, and active bans."""
        active_bans: List[Dict[str, Any]] = []

        if self._is_redis_connected and self._redis_client:
            try:
                ban_keys = self._redis_client.keys("ban:*")
                for key in ban_keys:
                    parts = key.split(":")
                    if len(parts) >= 3:
                        scope = parts[1]
                        ip = parts[2]
                        ttl = self._redis_client.ttl(key)
                        active_bans.append({
                            "ip": ip,
                            "scope": scope,
                            "remaining_ttl_seconds": ttl,
                            "storage": "redis"
                        })
            except Exception:
                pass

        now = time.time()
        with self._lock:
            for key, expire_at in self._mem_bans.items():
                if expire_at > now:
                    parts = key.split(":")
                    if len(parts) >= 3:
                        scope = parts[1]
                        ip = parts[2]
                        if not any(b["ip"] == ip and b["scope"] == scope for b in active_bans):
                            active_bans.append({
                                "ip": ip,
                                "scope": scope,
                                "remaining_ttl_seconds": int(expire_at - now),
                                "storage": "in_memory_fallback"
                            })

        return {
            "rate_limiting_enabled": settings.RATE_LIMIT_ENABLED,
            "backend": "redis" if self.is_connected else "in_memory_fallback",
            "redis_connected": self.is_connected,
            "redis_host": settings.REDIS_HOST,
            "redis_port": settings.REDIS_PORT,
            "redis_db": settings.REDIS_DB,
            "rules": {
                "auth_route": {
                    "limit_per_second": settings.AUTH_RATE_LIMIT_PER_SEC,
                    "ban_duration_seconds": settings.AUTH_BAN_DURATION_SEC,
                    "ban_duration_display": "1 hour"
                },
                "general_route": {
                    "burst_limit_per_second": settings.GENERAL_RATE_LIMIT_PER_SEC,
                    "sustained_limit_per_minute": settings.GENERAL_RATE_LIMIT_PER_MIN,
                    "ban_duration_seconds": settings.GENERAL_BAN_DURATION_SEC,
                    "ban_duration_display": "30 minutes"
                }
            },
            "total_active_bans": len(active_bans),
            "active_bans": active_bans
        }

    def reset_all(self) -> Dict[str, Any]:
        """Clears all counters and bans from Redis and in-memory store."""
        count = 0
        with self._lock:
            count += len(self._mem_bans) + len(self._mem_windows)
            self._mem_bans.clear()
            self._mem_windows.clear()

        if self._is_redis_connected and self._redis_client:
            try:
                keys = self._redis_client.keys("rate:*") + self._redis_client.keys("ban:*")
                if keys:
                    self._redis_client.delete(*keys)
                    count += len(keys)
            except Exception as e:
                obs_logger.debug(f"Redis reset error: {e}")

        return {"reset": True, "keys_cleared": count}


# Global singleton instance
rate_limiter = RedisRateLimiter()
