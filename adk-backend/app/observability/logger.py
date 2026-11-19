import sys
import json
import logging
from datetime import datetime, timezone
from collections import deque
from typing import List, Dict, Any, Optional
import threading

from app.observability.context import (
    request_id_ctx,
    trace_id_ctx,
    span_id_ctx,
    user_ctx,
    role_ctx,
)

# Thread-safe in-memory log buffer for dashboard queries
LOG_BUFFER_MAX_SIZE = 1000
_log_buffer: deque = deque(maxlen=LOG_BUFFER_MAX_SIZE)
_log_lock = threading.Lock()


class ANSIColor:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DEBUG = "\033[36m"     # Cyan
    INFO = "\033[32m"      # Green
    WARNING = "\033[33m"   # Yellow
    ERROR = "\033[31m"     # Red
    CRITICAL = "\033[35m"  # Magenta
    GREY = "\033[90m"


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_ctx.get(),
            "trace_id": trace_id_ctx.get(),
            "span_id": span_id_ctx.get(),
            "user": user_ctx.get(),
            "role": role_ctx.get(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Include custom extra fields if provided
        if hasattr(record, "extra_fields") and isinstance(record.extra_fields, dict):
            log_entry["data"] = record.extra_fields

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


class ColoredConsoleFormatter(logging.Formatter):
    """Formats log records for terminal output with ANSI colors and correlation IDs."""

    LEVEL_COLORS = {
        "DEBUG": ANSIColor.DEBUG,
        "INFO": ANSIColor.INFO,
        "WARNING": ANSIColor.WARNING,
        "ERROR": ANSIColor.ERROR,
        "CRITICAL": ANSIColor.CRITICAL,
    }

    def format(self, record: logging.LogRecord) -> str:
        color = self.LEVEL_COLORS.get(record.levelname, ANSIColor.RESET)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        trace_id = trace_id_ctx.get()
        user = user_ctx.get()
        role = role_ctx.get()

        meta_parts = []
        if trace_id:
            meta_parts.append(f"trace={trace_id[:8]}")
        if user or role:
            meta_parts.append(f"user={user or 'anon'}:{role or 'none'}")
        meta_str = f" {ANSIColor.GREY}[{', '.join(meta_parts)}]{ANSIColor.RESET}" if meta_parts else ""

        prefix = f"{ANSIColor.GREY}{ts}{ANSIColor.RESET} {color}{record.levelname:<7}{ANSIColor.RESET}{meta_str}"
        msg = f"{prefix} {record.getMessage()}"

        if hasattr(record, "extra_fields") and record.extra_fields:
            msg += f" {ANSIColor.GREY}{json.dumps(record.extra_fields)}{ANSIColor.RESET}"

        if record.exc_info:
            msg += f"\n{self.formatException(record.exc_info)}"

        return msg


class MemoryBufferHandler(logging.Handler):
    """Logging handler that appends structured log events to an in-memory circular deque."""

    def emit(self, record: logging.LogRecord):
        try:
            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "request_id": request_id_ctx.get(),
                "trace_id": trace_id_ctx.get(),
                "span_id": span_id_ctx.get(),
                "user": user_ctx.get(),
                "role": role_ctx.get(),
                "module": record.module,
                "line": record.lineno,
                "extra": getattr(record, "extra_fields", None),
            }
            if record.exc_info:
                entry["exception"] = self.format(record)

            with _log_lock:
                _log_buffer.append(entry)
        except Exception:
            self.handleError(record)


# Configure global application logger
logger = logging.getLogger("itcellbot")
logger.setLevel(logging.INFO)
logger.propagate = False

# Ensure handlers are only added once
if not logger.handlers:
    # 1. Console Handler (Colored Terminal)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(ColoredConsoleFormatter())
    logger.addHandler(console_handler)

    # 2. In-Memory Circular Buffer Handler (for API & UI)
    memory_handler = MemoryBufferHandler()
    logger.addHandler(memory_handler)


class ObservabilityLogger:
    """Convenient wrapper with helper methods for contextual logging."""

    @staticmethod
    def _log(level: int, msg: str, extra: Optional[Dict[str, Any]] = None, **kwargs):
        logger.log(level, msg, extra={"extra_fields": extra or {}}, **kwargs)

    @classmethod
    def debug(cls, msg: str, extra: Optional[Dict[str, Any]] = None):
        cls._log(logging.DEBUG, msg, extra)

    @classmethod
    def info(cls, msg: str, extra: Optional[Dict[str, Any]] = None):
        cls._log(logging.INFO, msg, extra)

    @classmethod
    def warning(cls, msg: str, extra: Optional[Dict[str, Any]] = None):
        cls._log(logging.WARNING, msg, extra)

    @classmethod
    def error(cls, msg: str, extra: Optional[Dict[str, Any]] = None, exc_info: bool = False):
        cls._log(logging.ERROR, msg, extra, exc_info=exc_info)

    @classmethod
    def critical(cls, msg: str, extra: Optional[Dict[str, Any]] = None, exc_info: bool = True):
        cls._log(logging.CRITICAL, msg, extra, exc_info=exc_info)


obs_logger = ObservabilityLogger()


def get_recent_logs(
    limit: int = 100,
    level: Optional[str] = None,
    trace_id: Optional[str] = None,
    role: Optional[str] = None,
    search: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieves filtered log entries from the in-memory ring buffer (newest first)."""
    with _log_lock:
        logs = list(_log_buffer)

    logs.reverse()

    filtered = []
    level_filter = level.upper() if level else None
    role_filter = role.lower() if role else None
    search_filter = search.lower() if search else None

    for item in logs:
        if level_filter and item["level"] != level_filter:
            continue
        if trace_id and (item.get("trace_id") or "") != trace_id:
            continue
        if role_filter and (item.get("role") or "").lower() != role_filter:
            continue
        if search_filter:
            text = f"{item['message']} {item.get('extra', '')}".lower()
            if search_filter not in text:
                continue

        filtered.append(item)
        if len(filtered) >= limit:
            break

    return filtered


def clear_logs() -> int:
    """Clears the in-memory log buffer."""
    with _log_lock:
        count = len(_log_buffer)
        _log_buffer.clear()
        return count
