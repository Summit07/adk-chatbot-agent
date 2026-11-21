import time
import os
import threading
from typing import Dict, Any, List, Optional
from collections import defaultdict
import psutil

# Start timestamp for uptime calculation
START_TIME = time.time()


class Counter:
    """Thread-safe Prometheus Counter metric."""
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self._values: Dict[tuple, float] = defaultdict(float)
        self._lock = threading.Lock()

    def inc(self, value: float = 1.0, **labels):
        key = tuple(sorted(labels.items()))
        with self._lock:
            self._values[key] += value

    def get_values(self) -> Dict[tuple, float]:
        with self._lock:
            return dict(self._values)

    def total(self) -> float:
        with self._lock:
            return sum(self._values.values())


class Gauge:
    """Thread-safe Prometheus Gauge metric."""
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self._values: Dict[tuple, float] = defaultdict(float)
        self._lock = threading.Lock()

    def set(self, value: float, **labels):
        key = tuple(sorted(labels.items()))
        with self._lock:
            self._values[key] = value

    def inc(self, value: float = 1.0, **labels):
        key = tuple(sorted(labels.items()))
        with self._lock:
            self._values[key] += value

    def dec(self, value: float = 1.0, **labels):
        key = tuple(sorted(labels.items()))
        with self._lock:
            self._values[key] -= value

    def get_values(self) -> Dict[tuple, float]:
        with self._lock:
            return dict(self._values)


class Histogram:
    """Thread-safe Prometheus Histogram metric with standard buckets."""
    def __init__(self, name: str, description: str, buckets: Optional[List[float]] = None):
        self.name = name
        self.description = description
        self.buckets = buckets or [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
        self._counts: Dict[tuple, int] = defaultdict(int)
        self._sums: Dict[tuple, float] = defaultdict(float)
        self._bucket_counts: Dict[tuple, Dict[float, int]] = defaultdict(lambda: defaultdict(int))
        self._lock = threading.Lock()

    def observe(self, value: float, **labels):
        key = tuple(sorted(labels.items()))
        with self._lock:
            self._counts[key] += 1
            self._sums[key] += value
            b_counts = self._bucket_counts[key]
            for b in self.buckets:
                if value <= b:
                    b_counts[b] += 1

    def get_data(self):
        with self._lock:
            return {
                "counts": dict(self._counts),
                "sums": dict(self._sums),
                "bucket_counts": {k: dict(v) for k, v in self._bucket_counts.items()},
                "buckets": self.buckets,
            }


class MetricsCollector:
    """
    Central Metrics Registry tracking performance, operational counts,
    Google ADK agent performance, and system telemetry.
    """

    def __init__(self):
        # 1. HTTP Metrics
        self.http_requests_total = Counter(
            "http_requests_total",
            "Total number of HTTP requests processed by endpoint and status code"
        )
        self.http_request_duration_seconds = Histogram(
            "http_request_duration_seconds",
            "HTTP request latency in seconds",
            buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
        )
        self.http_requests_in_flight = Gauge(
            "http_requests_in_flight",
            "Current number of in-flight active HTTP requests"
        )

        # 2. Google ADK Agent Metrics
        self.adk_agent_executions_total = Counter(
            "adk_agent_executions_total",
            "Total Google ADK agent executions partitioned by agent name and department role"
        )
        self.adk_agent_duration_seconds = Histogram(
            "adk_agent_duration_seconds",
            "Google ADK agent turn execution duration in seconds",
            buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0]
        )

        # 3. LLM Inference Metrics
        self.llm_calls_total = Counter(
            "llm_calls_total",
            "Total LLM inference calls by model and provider"
        )
        self.llm_duration_seconds = Histogram(
            "llm_duration_seconds",
            "LLM inference latency in seconds",
            buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0]
        )
        self.llm_characters_total = Counter(
            "llm_characters_total",
            "Total prompt and completion characters processed by model"
        )

        # 4. Vector Store & RAG Metrics
        self.vector_searches_total = Counter(
            "vector_searches_total",
            "Total vector similarity searches by active database engine and role"
        )
        self.vector_search_duration_seconds = Histogram(
            "vector_search_duration_seconds",
            "Vector search latency in seconds",
            buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0]
        )

        # 5. RBAC & Security Metrics
        self.rbac_decisions_total = Counter(
            "rbac_decisions_total",
            "Total RBAC access validation decisions by user role, target scope, and decision"
        )

        # 6. Redis Rate Limiting & Ban Metrics
        self.rate_limit_exceeded_total = Counter(
            "rate_limit_exceeded_total",
            "Total rate limit exceed events partitioned by route type and client"
        )
        self.rate_limit_bans_total = Counter(
            "rate_limit_bans_total",
            "Total ban events triggered partitioned by route type and duration seconds"
        )
        self.rate_limit_banned_requests_total = Counter(
            "rate_limit_banned_requests_total",
            "Total requests blocked because client is actively banned"
        )

    # -------------------------------------------------------------------------
    # Helper Recording Methods
    # -------------------------------------------------------------------------

    def record_http_request(self, method: str, path: str, status_code: int, duration_sec: float):
        # Normalize paths with path params to prevent high-cardinality explosions
        normalized_path = self._normalize_path(path)
        status_family = f"{status_code // 100}xx"
        self.http_requests_total.inc(
            method=method,
            endpoint=normalized_path,
            status=str(status_code),
            status_family=status_family
        )
        self.http_request_duration_seconds.observe(
            duration_sec,
            method=method,
            endpoint=normalized_path
        )

    def record_adk_agent_execution(self, agent_name: str, role: str, status: str, duration_sec: float):
        self.adk_agent_executions_total.inc(agent=agent_name, role=role, status=status)
        self.adk_agent_duration_seconds.observe(duration_sec, agent=agent_name, role=role)

    def record_llm_call(self, model: str, provider: str, status: str, duration_sec: float, char_count: int = 0):
        self.llm_calls_total.inc(model=model, provider=provider, status=status)
        self.llm_duration_seconds.observe(duration_sec, model=model, provider=provider)
        if char_count > 0:
            self.llm_characters_total.inc(value=char_count, model=model, provider=provider)

    def record_vector_search(self, db_type: str, role: str, duration_sec: float):
        self.vector_searches_total.inc(db_type=db_type, role=role)
        self.vector_search_duration_seconds.observe(duration_sec, db_type=db_type, role=role)

    def record_rbac_decision(self, role: str, target_department: str, decision: str):
        """decision is typically 'ALLOWED' or 'DENIED'"""
        self.rbac_decisions_total.inc(
            role=role.lower().strip(),
            target_department=target_department.lower().strip(),
            decision=decision.upper().strip()
        )

    def record_rate_limit_exceeded(self, route_type: str, client: str):
        self.rate_limit_exceeded_total.inc(route_type=route_type, client=client)

    def record_rate_limit_ban(self, route_type: str, duration_sec: int):
        self.rate_limit_bans_total.inc(route_type=route_type, duration_sec=str(duration_sec))

    def record_banned_request(self, route_type: str):
        self.rate_limit_banned_requests_total.inc(route_type=route_type)

    @staticmethod
    def _normalize_path(path: str) -> str:
        """Groups high-cardinality dynamic paths."""
        parts = path.strip("/").split("/")
        if len(parts) >= 3 and parts[0] == "documents":
            return "/documents/{role}/{filename}"
        if len(parts) >= 4 and parts[0] == "api" and parts[1] == "v1" and parts[2] == "documents":
            return "/api/v1/documents/{role}/{filename}"
        return path

    # -------------------------------------------------------------------------
    # Telemetry and Prometheus Exposition
    # -------------------------------------------------------------------------

    def get_system_stats(self) -> Dict[str, Any]:
        """Gathers system, process, and memory telemetry."""
        process = psutil.Process(os.getpid())
        mem_info = process.memory_info()
        uptime_sec = round(time.time() - START_TIME, 2)

        return {
            "uptime_seconds": uptime_sec,
            "process_cpu_percent": psutil.cpu_percent(interval=None),
            "process_memory_rss_bytes": mem_info.rss,
            "process_memory_rss_mb": round(mem_info.rss / (1024 * 1024), 2),
            "system_cpu_cores": psutil.cpu_count(logical=True),
            "system_total_memory_mb": round(psutil.virtual_memory().total / (1024 * 1024), 2),
            "system_available_memory_mb": round(psutil.virtual_memory().available / (1024 * 1024), 2),
            "system_memory_used_percent": psutil.virtual_memory().percent,
        }

    def to_prometheus_format(self) -> str:
        """Exports all registered metrics in standard Prometheus text exposition format."""
        lines = []

        def format_labels(label_tuple: tuple) -> str:
            if not label_tuple:
                return ""
            pairs = [f'{k}="{v}"' for k, v in label_tuple]
            return "{" + ",".join(pairs) + "}"

        # 1. System gauges
        sys_stats = self.get_system_stats()
        lines.append("# HELP process_uptime_seconds Time in seconds since application start")
        lines.append("# TYPE process_uptime_seconds gauge")
        lines.append(f"process_uptime_seconds {sys_stats['uptime_seconds']}")

        lines.append("# HELP process_cpu_percent CPU percentage utilized by the FastAPI process")
        lines.append("# TYPE process_cpu_percent gauge")
        lines.append(f"process_cpu_percent {sys_stats['process_cpu_percent']}")

        lines.append("# HELP process_resident_memory_bytes Resident memory allocated by process")
        lines.append("# TYPE process_resident_memory_bytes gauge")
        lines.append(f"process_resident_memory_bytes {sys_stats['process_memory_rss_bytes']}")

        # 2. HTTP Requests Total
        lines.append(f"# HELP {self.http_requests_total.name} {self.http_requests_total.description}")
        lines.append(f"# TYPE {self.http_requests_total.name} counter")
        for labels, val in self.http_requests_total.get_values().items():
            lines.append(f"{self.http_requests_total.name}{format_labels(labels)} {val}")

        # 3. HTTP In Flight
        lines.append(f"# HELP {self.http_requests_in_flight.name} {self.http_requests_in_flight.description}")
        lines.append(f"# TYPE {self.http_requests_in_flight.name} gauge")
        for labels, val in self.http_requests_in_flight.get_values().items():
            lines.append(f"{self.http_requests_in_flight.name}{format_labels(labels)} {val}")

        # 4. Google ADK Agent Executions
        lines.append(f"# HELP {self.adk_agent_executions_total.name} {self.adk_agent_executions_total.description}")
        lines.append(f"# TYPE {self.adk_agent_executions_total.name} counter")
        for labels, val in self.adk_agent_executions_total.get_values().items():
            lines.append(f"{self.adk_agent_executions_total.name}{format_labels(labels)} {val}")

        # 5. LLM Calls
        lines.append(f"# HELP {self.llm_calls_total.name} {self.llm_calls_total.description}")
        lines.append(f"# TYPE {self.llm_calls_total.name} counter")
        for labels, val in self.llm_calls_total.get_values().items():
            lines.append(f"{self.llm_calls_total.name}{format_labels(labels)} {val}")

        # 6. Vector Searches
        lines.append(f"# HELP {self.vector_searches_total.name} {self.vector_searches_total.description}")
        lines.append(f"# TYPE {self.vector_searches_total.name} counter")
        for labels, val in self.vector_searches_total.get_values().items():
            lines.append(f"{self.vector_searches_total.name}{format_labels(labels)} {val}")

        # 7. RBAC Decisions
        lines.append(f"# HELP {self.rbac_decisions_total.name} {self.rbac_decisions_total.description}")
        lines.append(f"# TYPE {self.rbac_decisions_total.name} counter")
        for labels, val in self.rbac_decisions_total.get_values().items():
            lines.append(f"{self.rbac_decisions_total.name}{format_labels(labels)} {val}")

        # 8. Rate Limiting Metrics
        lines.append(f"# HELP {self.rate_limit_exceeded_total.name} {self.rate_limit_exceeded_total.description}")
        lines.append(f"# TYPE {self.rate_limit_exceeded_total.name} counter")
        for labels, val in self.rate_limit_exceeded_total.get_values().items():
            lines.append(f"{self.rate_limit_exceeded_total.name}{format_labels(labels)} {val}")

        lines.append(f"# HELP {self.rate_limit_bans_total.name} {self.rate_limit_bans_total.description}")
        lines.append(f"# TYPE {self.rate_limit_bans_total.name} counter")
        for labels, val in self.rate_limit_bans_total.get_values().items():
            lines.append(f"{self.rate_limit_bans_total.name}{format_labels(labels)} {val}")

        lines.append(f"# HELP {self.rate_limit_banned_requests_total.name} {self.rate_limit_banned_requests_total.description}")
        lines.append(f"# TYPE {self.rate_limit_banned_requests_total.name} counter")
        for labels, val in self.rate_limit_banned_requests_total.get_values().items():
            lines.append(f"{self.rate_limit_banned_requests_total.name}{format_labels(labels)} {val}")

        # 9. Histograms
        for hist in [self.http_request_duration_seconds, self.adk_agent_duration_seconds, self.vector_search_duration_seconds, self.llm_duration_seconds]:
            data = hist.get_data()
            lines.append(f"# HELP {hist.name} {hist.description}")
            lines.append(f"# TYPE {hist.name} histogram")
            for key, count in data["counts"].items():
                lbls_dict = dict(key)
                b_counts = data["bucket_counts"].get(key, {})
                for b in data["buckets"]:
                    b_lbls = tuple(sorted({**lbls_dict, "le": str(b)}.items()))
                    lines.append(f"{hist.name}_bucket{format_labels(b_lbls)} {b_counts.get(b, 0)}")
                # +Inf bucket
                inf_lbls = tuple(sorted({**lbls_dict, "le": "+Inf"}.items()))
                lines.append(f"{hist.name}_bucket{format_labels(inf_lbls)} {count}")
                lines.append(f"{hist.name}_count{format_labels(key)} {count}")
                lines.append(f"{hist.name}_sum{format_labels(key)} {round(data['sums'].get(key, 0.0), 4)}")

        return "\n".join(lines) + "\n"

    def to_dashboard_summary(self) -> Dict[str, Any]:
        """Provides aggregated metrics formatted cleanly for the Next.js UI dashboard."""
        sys_stats = self.get_system_stats()
        http_data = self.http_request_duration_seconds.get_data()
        total_requests = sum(http_data["counts"].values())
        total_http_time = sum(http_data["sums"].values())
        avg_latency_ms = round((total_http_time / total_requests * 1000), 2) if total_requests > 0 else 0.0

        # Calculate error rate from http_requests_total
        all_reqs = self.http_requests_total.get_values()
        errors = sum(v for k, v in all_reqs.items() if dict(k).get("status_family") in ["4xx", "5xx"])
        all_count = sum(all_reqs.values())
        error_rate_pct = round((errors / all_count * 100), 2) if all_count > 0 else 0.0

        # ADK agent breakdown by role
        agent_counts = defaultdict(int)
        for k, v in self.adk_agent_executions_total.get_values().items():
            role = dict(k).get("role", "unknown")
            agent_counts[role] += int(v)

        # RBAC breakdown
        rbac_counts = {"ALLOWED": 0, "DENIED": 0}
        for k, v in self.rbac_decisions_total.get_values().items():
            dec = dict(k).get("decision", "ALLOWED")
            if dec in rbac_counts:
                rbac_counts[dec] += int(v)

        # Vector searches breakdown by db
        vector_db_counts = defaultdict(int)
        for k, v in self.vector_searches_total.get_values().items():
            db = dict(k).get("db_type", "postgres")
            vector_db_counts[db] += int(v)

        return {
            "system": sys_stats,
            "http": {
                "total_requests": int(total_requests),
                "avg_latency_ms": avg_latency_ms,
                "error_rate_pct": error_rate_pct,
                "active_in_flight": int(sum(self.http_requests_in_flight.get_values().values())),
            },
            "adk_agents": {
                "total_executions": int(self.adk_agent_executions_total.total()),
                "by_role": dict(agent_counts),
            },
            "rbac": {
                "allowed": rbac_counts["ALLOWED"],
                "denied": rbac_counts["DENIED"],
                "total_checks": sum(rbac_counts.values()),
            },
            "vector_searches": {
                "total": int(self.vector_searches_total.total()),
                "by_db": dict(vector_db_counts),
            },
            "llm": {
                "total_calls": int(self.llm_calls_total.total()),
            },
            "rate_limiting": {
                "exceeded_total": int(self.rate_limit_exceeded_total.total()),
                "bans_total": int(self.rate_limit_bans_total.total()),
                "banned_requests_blocked": int(self.rate_limit_banned_requests_total.total()),
            }
        }


metrics = MetricsCollector()
