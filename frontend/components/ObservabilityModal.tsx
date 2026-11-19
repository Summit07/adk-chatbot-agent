"use client";

import { useState, useEffect, useCallback } from "react";
import {
  X,
  Activity,
  Cpu,
  HardDrive,
  BarChart3,
  Layers,
  Terminal,
  RefreshCw,
  Clock,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ExternalLink,
  Search,
  ChevronRight,
  ChevronDown,
  Trash2,
  ShieldCheck,
  ShieldAlert,
  Database,
  Bot,
} from "lucide-react";
import {
  api,
  ObservabilitySummary,
  TraceSummaryItem,
  TraceDetail,
  SpanNode,
  LogsResponse,
  LogEntry,
  API_BASE_URL,
} from "@/lib/api";

interface ObservabilityModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function ObservabilityModal({ isOpen, onClose }: ObservabilityModalProps) {
  const [activeTab, setActiveTab] = useState<"metrics" | "traces" | "logs">("metrics");
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Tab 1: Metrics
  const [metrics, setMetrics] = useState<ObservabilitySummary | null>(null);

  // Tab 2: Traces
  const [traces, setTraces] = useState<TraceSummaryItem[]>([]);
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null);
  const [traceDetail, setTraceDetail] = useState<TraceDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // Tab 3: Logs
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [logLevel, setLogLevel] = useState<string>("");
  const [logSearch, setLogSearch] = useState<string>("");
  const [expandedLogIdx, setExpandedLogIdx] = useState<number | null>(null);

  const fetchMetrics = useCallback(async () => {
    try {
      const data = await api.getObservabilityMetrics();
      if (data) setMetrics(data);
    } catch {
      // ignore
    }
  }, []);

  const fetchTraces = useCallback(async () => {
    try {
      const data = await api.listTraces(40);
      setTraces(data);
    } catch {
      // ignore
    }
  }, []);

  const fetchLogs = useCallback(async () => {
    try {
      const data = await api.listLogs(60, logLevel || undefined, undefined, logSearch || undefined);
      if (data) setLogs(data.logs);
    } catch {
      // ignore
    }
  }, [logLevel, logSearch]);

  const loadData = useCallback(async () => {
    setLoading(true);
    if (activeTab === "metrics") await fetchMetrics();
    else if (activeTab === "traces") await fetchTraces();
    else if (activeTab === "logs") await fetchLogs();
    setLoading(false);
  }, [activeTab, fetchMetrics, fetchTraces, fetchLogs]);

  // Initial load on open and tab switch
  useEffect(() => {
    if (isOpen) {
      loadData();
    }
  }, [isOpen, activeTab, loadData]);

  // Auto-refresh interval (every 3 seconds)
  useEffect(() => {
    if (!isOpen || !autoRefresh) return;
    const interval = setInterval(() => {
      if (activeTab === "metrics") fetchMetrics();
      else if (activeTab === "traces") fetchTraces();
      else if (activeTab === "logs") fetchLogs();
    }, 3000);
    return () => clearInterval(interval);
  }, [isOpen, autoRefresh, activeTab, fetchMetrics, fetchTraces, fetchLogs]);

  // Load trace detail when a trace is clicked
  useEffect(() => {
    if (!selectedTraceId) {
      setTraceDetail(null);
      return;
    }
    let isCurrent = true;
    setLoadingDetail(true);
    api.getTraceDetail(selectedTraceId).then((data) => {
      if (isCurrent) {
        setTraceDetail(data);
        setLoadingDetail(false);
      }
    });
    return () => {
      isCurrent = false;
    };
  }, [selectedTraceId]);

  const handleClearBuffers = async () => {
    if (!confirm("Are you sure you want to clear stored trace and log buffers?")) return;
    await api.clearObservability();
    await loadData();
    setSelectedTraceId(null);
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-950/60 backdrop-blur-md animate-in fade-in duration-200">
      <div className="relative flex flex-col w-full max-w-5xl h-[88vh] rounded-3xl border border-slate-200/80 bg-white shadow-2xl overflow-hidden dark:border-slate-800/80 dark:bg-slate-950">
        {/* Top Header */}
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-900/60 backdrop-blur-md">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-tr from-cyan-500 via-indigo-600 to-purple-600 p-0.5 shadow-md shadow-indigo-500/20">
              <div className="flex h-full w-full items-center justify-center rounded-[14px] bg-white dark:bg-slate-950">
                <Activity className="h-5 w-5 text-indigo-600 dark:text-cyan-400" />
              </div>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  Observability & Telemetry Center
                </h2>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-400 flex items-center gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  Live Monitoring
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Distributed Tracing, Prometheus Metrics & Contextual Audit Logs
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Auto-refresh toggle */}
            <button
              onClick={() => setAutoRefresh(!autoRefresh)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all ${
                autoRefresh
                  ? "border-emerald-300 bg-emerald-50 text-emerald-700 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300"
                  : "border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400"
              }`}
              title="Toggle automatic live poll every 3 seconds"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${autoRefresh ? "animate-spin text-emerald-500" : ""}`} />
              <span>{autoRefresh ? "Live 3s" : "Paused"}</span>
            </button>

            {/* Manual Refresh */}
            <button
              onClick={loadData}
              disabled={loading}
              className="p-2 rounded-xl border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
              title="Refresh telemetry"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            </button>

            {/* Raw Prometheus endpoint link */}
            <a
              href={`${API_BASE_URL}/metrics`}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-slate-700"
              title="View Raw Prometheus Text Exposition Endpoint"
            >
              <span>/metrics</span>
              <ExternalLink className="h-3 w-3 text-slate-400" />
            </a>

            {/* Close button */}
            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Tab Selection Bar */}
        <div className="flex items-center justify-between border-b border-slate-200 px-6 bg-slate-100/50 dark:border-slate-800 dark:bg-slate-900/40">
          <div className="flex gap-2">
            <button
              onClick={() => setActiveTab("metrics")}
              className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 transition-all ${
                activeTab === "metrics"
                  ? "border-indigo-600 text-indigo-600 dark:border-cyan-400 dark:text-cyan-400"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              <BarChart3 className="h-4 w-4" />
              <span>Metrics & Telemetry</span>
            </button>

            <button
              onClick={() => setActiveTab("traces")}
              className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 transition-all ${
                activeTab === "traces"
                  ? "border-indigo-600 text-indigo-600 dark:border-cyan-400 dark:text-cyan-400"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              <Layers className="h-4 w-4" />
              <span>Distributed Traces</span>
              {traces.length > 0 && (
                <span className="rounded-full bg-slate-200 px-1.5 py-0.2 text-[10px] text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {traces.length}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveTab("logs")}
              className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 transition-all ${
                activeTab === "logs"
                  ? "border-indigo-600 text-indigo-600 dark:border-cyan-400 dark:text-cyan-400"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              <Terminal className="h-4 w-4" />
              <span>Structured Logs</span>
              {logs.length > 0 && (
                <span className="rounded-full bg-slate-200 px-1.5 py-0.2 text-[10px] text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {logs.length}
                </span>
              )}
            </button>
          </div>

          <button
            onClick={handleClearBuffers}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400 hover:text-rose-500 transition-colors py-2 px-3"
            title="Clear in-memory traces and logs"
          >
            <Trash2 className="h-3.5 w-3.5" />
            <span>Clear Buffer</span>
          </button>
        </div>

        {/* Main Content Area */}
        <div className="flex-1 overflow-y-auto p-6">
          {/* TAB 1: METRICS */}
          {activeTab === "metrics" && metrics && (
            <div className="space-y-6">
              {/* High-Level KPI Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-slate-900/60 shadow-sm">
                  <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold mb-1">
                    <span>Total HTTP Requests</span>
                    <BarChart3 className="h-4 w-4 text-indigo-500" />
                  </div>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {metrics.http.total_requests}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 flex items-center gap-1">
                    <span>Active in flight:</span>
                    <span className="font-bold text-indigo-600 dark:text-indigo-400">{metrics.http.active_in_flight}</span>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-slate-900/60 shadow-sm">
                  <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold mb-1">
                    <span>Avg HTTP Latency</span>
                    <Clock className="h-4 w-4 text-cyan-500" />
                  </div>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {metrics.http.avg_latency_ms} <span className="text-sm font-normal text-slate-400">ms</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    P95 / P99 bounded histogram
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-slate-900/60 shadow-sm">
                  <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold mb-1">
                    <span>Error Rate</span>
                    <AlertTriangle className={`h-4 w-4 ${metrics.http.error_rate_pct > 0 ? "text-amber-500" : "text-emerald-500"}`} />
                  </div>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {metrics.http.error_rate_pct}%
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    4xx & 5xx HTTP responses
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800/80 dark:bg-slate-900/60 shadow-sm">
                  <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold mb-1">
                    <span>Process Memory (RSS)</span>
                    <HardDrive className="h-4 w-4 text-purple-500" />
                  </div>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {metrics.system.process_memory_rss_mb} <span className="text-sm font-normal text-slate-400">MB</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 flex items-center gap-1">
                    <span>Host RAM Used:</span>
                    <span className="font-semibold">{metrics.system.system_memory_used_percent}%</span>
                  </div>
                </div>
              </div>

              {/* Middle Section: Google ADK Invocations by Department & RBAC Decisions */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* ADK Department Agent Activity */}
                <div className="rounded-2xl border border-slate-200/80 bg-white p-5 dark:border-slate-800/80 dark:bg-slate-900 shadow-sm">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <Bot className="h-5 w-5 text-indigo-500" />
                      <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                        Google ADK Agent Executions by Department
                      </h3>
                    </div>
                    <span className="text-xs font-semibold text-slate-400">
                      Total: {metrics.adk_agents.total_executions}
                    </span>
                  </div>

                  {Object.keys(metrics.adk_agents.by_role).length === 0 ? (
                    <div className="py-8 text-center text-xs text-slate-400">
                      No agent executions recorded yet. Submit queries in chat to see real-time distribution!
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {Object.entries(metrics.adk_agents.by_role).map(([role, count]) => {
                        const maxVal = Math.max(...Object.values(metrics.adk_agents.by_role), 1);
                        const pct = Math.round((count / maxVal) * 100);
                        return (
                          <div key={role} className="space-y-1">
                            <div className="flex justify-between text-xs font-medium">
                              <span className="capitalize font-semibold text-slate-700 dark:text-slate-300">
                                {role} Agent
                              </span>
                              <span className="text-slate-500 dark:text-slate-400">{count} turns</span>
                            </div>
                            <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-cyan-500 transition-all duration-500"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* RBAC Security Decisions (Allowed vs Denied) */}
                <div className="rounded-2xl border border-slate-200/80 bg-white p-5 dark:border-slate-800/80 dark:bg-slate-900 shadow-sm">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="h-5 w-5 text-emerald-500" />
                      <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                        RBAC Security Decisions
                      </h3>
                    </div>
                    <span className="text-xs font-semibold text-slate-400">
                      Total Checks: {metrics.rbac.total_checks}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 my-2">
                    <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 dark:border-emerald-950 dark:bg-emerald-950/30">
                      <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 text-xs font-bold mb-1">
                        <CheckCircle2 className="h-4 w-4" />
                        <span>Allowed Access</span>
                      </div>
                      <div className="text-2xl font-black text-emerald-800 dark:text-emerald-300">
                        {metrics.rbac.allowed}
                      </div>
                      <p className="text-[10px] text-emerald-600 dark:text-emerald-500 mt-1">
                        Within permitted department clearance
                      </p>
                    </div>

                    <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-4 dark:border-rose-950 dark:bg-rose-950/30">
                      <div className="flex items-center gap-2 text-rose-700 dark:text-rose-400 text-xs font-bold mb-1">
                        <ShieldAlert className="h-4 w-4" />
                        <span>Denied / Refused</span>
                      </div>
                      <div className="text-2xl font-black text-rose-800 dark:text-rose-300">
                        {metrics.rbac.denied}
                      </div>
                      <p className="text-[10px] text-rose-600 dark:text-rose-500 mt-1">
                        Cross-department boundary violations blocked
                      </p>
                    </div>
                  </div>

                  {/* Vector DB Breakdown */}
                  <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-600 dark:text-slate-400 flex items-center gap-1.5">
                      <Database className="h-4 w-4 text-cyan-500" />
                      Vector Searches by Engine:
                    </span>
                    <div className="flex gap-2">
                      {Object.entries(metrics.vector_searches.by_db).map(([db, cnt]) => (
                        <span key={db} className="rounded-md bg-slate-100 dark:bg-slate-800 px-2 py-0.5 font-bold uppercase text-[10px] text-slate-700 dark:text-slate-300">
                          {db}: {cnt}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Host & Telemetry Footer Card */}
              <div className="rounded-2xl border border-slate-200/80 bg-slate-50/60 p-4 dark:border-slate-800/80 dark:bg-slate-900/40 text-xs text-slate-500 dark:text-slate-400 flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-6">
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-4 w-4 text-slate-400" />
                    <span>Uptime:</span>
                    <span className="font-bold text-slate-800 dark:text-slate-200">
                      {Math.floor(metrics.system.uptime_seconds / 60)}m {Math.floor(metrics.system.uptime_seconds % 60)}s
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Cpu className="h-4 w-4 text-slate-400" />
                    <span>CPU Cores:</span>
                    <span className="font-bold text-slate-800 dark:text-slate-200">
                      {metrics.system.system_cpu_cores || "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <HardDrive className="h-4 w-4 text-slate-400" />
                    <span>System RAM:</span>
                    <span className="font-bold text-slate-800 dark:text-slate-200">
                      {Math.round(metrics.system.system_total_memory_mb / 1024)} GB
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span className="text-[11px] text-slate-400">OpenTelemetry Tracer Provider Active</span>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: DISTRIBUTED TRACES WATERFALL */}
          {activeTab === "traces" && (
            <div className="grid grid-cols-1 md:grid-cols-12 gap-6 h-full">
              {/* Left Column: Trace List (5 cols) */}
              <div className="md:col-span-5 flex flex-col rounded-2xl border border-slate-200/80 bg-white dark:border-slate-800/80 dark:bg-slate-900 overflow-hidden">
                <div className="p-3 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/60 flex items-center justify-between text-xs font-bold text-slate-700 dark:text-slate-300">
                  <span>Recent Request Traces</span>
                  <span className="text-[11px] text-slate-400 font-normal">Click to view waterfall</span>
                </div>

                <div className="flex-1 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
                  {traces.length === 0 ? (
                    <div className="p-8 text-center text-xs text-slate-400">
                      No request traces captured yet.
                    </div>
                  ) : (
                    traces.map((t) => {
                      const isSelected = selectedTraceId === t.trace_id;
                      return (
                        <button
                          key={t.trace_id}
                          onClick={() => setSelectedTraceId(t.trace_id)}
                          className={`w-full text-left p-3.5 transition-colors flex items-center justify-between text-xs ${
                            isSelected
                              ? "bg-indigo-50/80 dark:bg-indigo-950/40 border-l-4 border-indigo-600 dark:border-cyan-400"
                              : "hover:bg-slate-50 dark:hover:bg-slate-800/50"
                          }`}
                        >
                          <div className="space-y-1 overflow-hidden pr-2">
                            <div className="flex items-center gap-2">
                              <span
                                className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                  t.status_code >= 400
                                    ? "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-400"
                                    : "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-400"
                                }`}
                              >
                                {t.status_code}
                              </span>
                              <span className="font-semibold text-slate-800 dark:text-slate-200 truncate">
                                {t.endpoint}
                              </span>
                            </div>
                            <div className="text-[10px] text-slate-400 flex items-center gap-2">
                              <span className="font-mono text-slate-500">ID: {t.trace_id.slice(0, 8)}...</span>
                              {t.role && (
                                <span className="rounded bg-slate-100 dark:bg-slate-800 px-1 py-0.2 capitalize">
                                  {t.role}
                                </span>
                              )}
                              <span>• {t.span_count} spans</span>
                            </div>
                          </div>

                          <div className="text-right flex-shrink-0">
                            <div className="font-bold text-slate-700 dark:text-slate-300">
                              {t.duration_ms}ms
                            </div>
                            <ChevronRight className="h-4 w-4 text-slate-400 ml-auto mt-1" />
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>

              {/* Right Column: Waterfall Tree View (7 cols) */}
              <div className="md:col-span-7 flex flex-col rounded-2xl border border-slate-200/80 bg-white dark:border-slate-800/80 dark:bg-slate-900 overflow-hidden">
                <div className="p-3 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/60 flex items-center justify-between text-xs font-bold text-slate-700 dark:text-slate-300">
                  <span>Distributed Span Waterfall</span>
                  {selectedTraceId && (
                    <span className="font-mono text-[11px] text-indigo-600 dark:text-cyan-400">
                      Trace: {selectedTraceId}
                    </span>
                  )}
                </div>

                <div className="flex-1 overflow-y-auto p-4">
                  {loadingDetail ? (
                    <div className="flex h-full items-center justify-center py-12 text-xs text-slate-400">
                      <RefreshCw className="h-5 w-5 animate-spin mr-2 text-indigo-500" />
                      Loading span hierarchy...
                    </div>
                  ) : !traceDetail || !traceDetail.root_span ? (
                    <div className="flex h-full items-center justify-center py-12 text-center text-xs text-slate-400">
                      Select a trace on the left to inspect its nested span waterfall and latency timeline.
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {/* Trace Meta Summary Banner */}
                      <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-900/50 text-xs flex justify-between items-center">
                        <div>
                          <span className="font-bold text-slate-800 dark:text-slate-200">
                            {traceDetail.endpoint}
                          </span>
                          <p className="text-[11px] text-slate-400">
                            Role: {traceDetail.role || "N/A"} • Spans: {traceDetail.span_count} • Status: {traceDetail.status_code}
                          </p>
                        </div>
                        <div className="text-right">
                          <span className="text-sm font-black text-indigo-600 dark:text-cyan-400">
                            {traceDetail.duration_ms} ms
                          </span>
                        </div>
                      </div>

                      {/* Recursive Span Waterfall */}
                      <div className="space-y-2 border-l-2 border-slate-200 dark:border-slate-800 pl-3 ml-2">
                        <SpanWaterfallNode
                          node={traceDetail.root_span}
                          rootDurationMs={Math.max(traceDetail.duration_ms, 1)}
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: STRUCTURED LOGS */}
          {activeTab === "logs" && (
            <div className="space-y-4">
              {/* Controls bar */}
              <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-2xl border border-slate-200 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-900/60">
                <div className="flex items-center gap-2 flex-1 max-w-md">
                  <Search className="h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    placeholder="Search logs by keyword or trace ID..."
                    value={logSearch}
                    onChange={(e) => setLogSearch(e.target.value)}
                    className="w-full bg-transparent text-xs text-slate-800 dark:text-slate-200 focus:outline-none"
                  />
                  {logSearch && (
                    <button onClick={() => setLogSearch("")} className="text-slate-400 hover:text-slate-600">
                      <X className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-500 dark:text-slate-400 font-semibold">Level:</span>
                  <select
                    value={logLevel}
                    onChange={(e) => setLogLevel(e.target.value)}
                    className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 focus:outline-none"
                  >
                    <option value="">ALL LEVELS</option>
                    <option value="INFO">INFO</option>
                    <option value="WARNING">WARNING</option>
                    <option value="ERROR">ERROR</option>
                    <option value="DEBUG">DEBUG</option>
                  </select>
                </div>
              </div>

              {/* Logs Stream */}
              <div className="rounded-2xl border border-slate-200/80 bg-white dark:border-slate-800/80 dark:bg-slate-900 overflow-hidden divide-y divide-slate-100 dark:divide-slate-800 font-mono text-[11px]">
                {logs.length === 0 ? (
                  <div className="p-8 text-center text-xs text-slate-400 font-sans">
                    No log records match the current filters.
                  </div>
                ) : (
                  logs.map((log, idx) => {
                    const isExpanded = expandedLogIdx === idx;
                    const levelColor =
                      log.level === "ERROR" || log.level === "CRITICAL"
                        ? "text-rose-600 bg-rose-50 dark:bg-rose-950/50 dark:text-rose-400 border-rose-200 dark:border-rose-900"
                        : log.level === "WARNING"
                        ? "text-amber-600 bg-amber-50 dark:bg-amber-950/50 dark:text-amber-400 border-amber-200 dark:border-amber-900"
                        : "text-emerald-600 bg-emerald-50 dark:bg-emerald-950/50 dark:text-emerald-400 border-emerald-200 dark:border-emerald-900";

                    return (
                      <div key={idx} className="p-3 hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                        <div
                          className="flex items-start justify-between gap-3 cursor-pointer"
                          onClick={() => setExpandedLogIdx(isExpanded ? null : idx)}
                        >
                          <div className="flex items-start gap-2.5 overflow-hidden">
                            <span className={`px-1.5 py-0.5 rounded border text-[9px] font-bold ${levelColor}`}>
                              {log.level}
                            </span>
                            <span className="text-slate-400 flex-shrink-0">
                              {log.timestamp.slice(11, 19)}
                            </span>
                            <span className="text-slate-800 dark:text-slate-200 truncate">
                              {log.message}
                            </span>
                          </div>

                          <div className="flex items-center gap-2 flex-shrink-0 text-[10px] text-slate-400">
                            {log.trace_id && (
                              <span className="rounded bg-slate-100 dark:bg-slate-800 px-1 py-0.5 font-mono">
                                trace={log.trace_id.slice(0, 6)}
                              </span>
                            )}
                            {log.role && (
                              <span className="rounded bg-slate-100 dark:bg-slate-800 px-1 py-0.5 capitalize">
                                {log.role}
                              </span>
                            )}
                            <ChevronDown className={`h-3.5 w-3.5 transition-transform ${isExpanded ? "rotate-180" : ""}`} />
                          </div>
                        </div>

                        {/* Expanded details */}
                        {isExpanded && (
                          <div className="mt-3 p-3 rounded-xl bg-slate-100/70 dark:bg-slate-950 text-slate-700 dark:text-slate-300 text-[10px] space-y-1">
                            <div><strong>Logger:</strong> {log.logger}</div>
                            {log.module && <div><strong>Location:</strong> {log.module}:{log.line}</div>}
                            {log.trace_id && <div><strong>Trace ID:</strong> {log.trace_id}</div>}
                            {log.request_id && <div><strong>Request ID:</strong> {log.request_id}</div>}
                            {log.user && <div><strong>User:</strong> {log.user}</div>}
                            {log.extra && (
                              <div className="mt-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                                <strong>Metadata JSON:</strong>
                                <pre className="mt-1 p-2 rounded bg-white dark:bg-slate-900 overflow-x-auto text-[10px]">
                                  {JSON.stringify(log.extra, null, 2)}
                                </pre>
                              </div>
                            )}
                            {log.exception && (
                              <div className="mt-2 pt-2 border-t border-rose-200 dark:border-rose-900 text-rose-600 dark:text-rose-400">
                                <strong>Exception:</strong>
                                <pre className="mt-1 p-2 rounded bg-rose-50 dark:bg-rose-950/60 overflow-x-auto text-[10px]">
                                  {log.exception}
                                </pre>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// -----------------------------------------------------------------------------
// Recursive Span Waterfall Node Component
// -----------------------------------------------------------------------------

function SpanWaterfallNode({
  node,
  rootDurationMs,
  depth = 0,
}: {
  node: SpanNode;
  rootDurationMs: number;
  depth?: number;
}) {
  const [expanded, setExpanded] = useState(true);
  const barWidthPct = Math.max(Math.min(Math.round((node.duration_ms / rootDurationMs) * 100), 100), 4);

  const isError = node.status === "ERROR";

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs p-2 rounded-xl border border-slate-200/70 bg-slate-50/50 dark:border-slate-800/60 dark:bg-slate-900/40">
        <div className="flex items-center gap-2 overflow-hidden flex-1 pr-3">
          {node.children.length > 0 && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="p-0.5 text-slate-400 hover:text-slate-600"
            >
              <ChevronDown className={`h-3 w-3 transition-transform ${expanded ? "" : "-rotate-90"}`} />
            </button>
          )}

          <div className="flex items-center gap-1.5 truncate">
            <span
              className={`h-2 w-2 rounded-full ${
                isError ? "bg-rose-500" : "bg-emerald-500"
              }`}
            />
            <span className="font-semibold text-slate-800 dark:text-slate-200 font-mono text-[11px] truncate">
              {node.name}
            </span>
          </div>

          {/* Key attributes chip */}
          {node.attributes["vector.db_type"] && (
            <span className="rounded bg-cyan-100 dark:bg-cyan-950/60 text-cyan-700 dark:text-cyan-300 px-1.5 py-0.2 text-[9px] font-bold uppercase">
              {node.attributes["vector.db_type"]}
            </span>
          )}
          {node.attributes["adk.agent_name"] && (
            <span className="rounded bg-indigo-100 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 px-1.5 py-0.2 text-[9px] font-bold">
              {node.attributes["adk.agent_name"]}
            </span>
          )}
          {node.attributes["llm.model"] && (
            <span className="rounded bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 px-1.5 py-0.2 text-[9px] font-bold">
              {node.attributes["llm.model"]}
            </span>
          )}
          {node.attributes["rbac.decision"] && (
            <span
              className={`rounded px-1.5 py-0.2 text-[9px] font-bold ${
                node.attributes["rbac.decision"] === "ALLOWED"
                  ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                  : "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300"
              }`}
            >
              {node.attributes["rbac.decision"]}
            </span>
          )}
        </div>

        {/* Visual Latency Bar & Value */}
        <div className="flex items-center gap-3 w-40 flex-shrink-0">
          <div className="h-2 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
            <div
              className={`h-full rounded-full ${
                isError
                  ? "bg-rose-500"
                  : "bg-gradient-to-r from-cyan-500 via-indigo-500 to-purple-500"
              }`}
              style={{ width: `${barWidthPct}%` }}
            />
          </div>
          <span className="text-[11px] font-mono font-bold text-slate-700 dark:text-slate-300 text-right w-14">
            {node.duration_ms}ms
          </span>
        </div>
      </div>

      {/* Recursive children spans */}
      {expanded && node.children.length > 0 && (
        <div className="pl-4 border-l border-slate-200/80 dark:border-slate-800/80 space-y-1 ml-3 mt-1">
          {node.children.map((child) => (
            <SpanWaterfallNode
              key={child.span_id}
              node={child}
              rootDurationMs={rootDurationMs}
              depth={depth + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
}
