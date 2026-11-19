/**
 * ChatBot FastAPI Backend Client
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface UserSession {
  username: string;
  role: string;
  token: string;
}

export interface DocumentSource {
  filename: string;
  role: string;
  snippet: string;
  similarity_score?: number;
}

export interface ChatResponse {
  response: string;
  role: string;
  query: string;
  sources: DocumentSource[];
  latency_ms?: number;
}

export interface RoleVectorStatus {
  role: string;
  chunks_count: number;
  documents_count: number;
  ready: boolean;
  file_sources: string[];
  status_message: string;
  db_type?: string;
}

export interface VectorStatusResponse {
  status: string;
  active_vector_db: "postgres" | "chromadb" | "faiss" | string;
  primary_vector_db: string;
  secondary_vector_db: string;
  tertiary_vector_db?: string;
  vector_dir: string;
  available_backends: string[];
  roles: Record<string, RoleVectorStatus>;
}

export interface SystemInfo {
  app_name: string;
  version: string;
  python_version: string;
  embedding_model: string;
  groq_model: string;
  groq_api_key_configured: boolean;
  google_api_key_configured: boolean;
  active_vector_db: string;
  primary_vector_db: string;
  secondary_vector_db: string;
  tertiary_vector_db?: string;
  user_db_type?: string;
  roles: string[];
  total_users_registered: number;
}

export interface DocumentItem {
  filename: string;
  role: string;
  file_type: string;
  file_size_bytes: number;
  last_modified: string;
  preview?: string;
}

export interface RoleDocumentsSummary {
  role: string;
  documents_count: number;
  total_size_bytes: number;
  documents: DocumentItem[];
}

export interface DocumentUploadResponse {
  status: string;
  filename: string;
  role: string;
  file_path: string;
  file_size_bytes: number;
  chunks_indexed: number;
  active_vector_db: string;
  message: string;
}

export interface DocumentDeleteResponse {
  status: string;
  filename: string;
  role: string;
  remaining_chunks: number;
  message: string;
}

// -----------------------------------------------------------------------------
// 📊 Observability, Metrics & Distributed Tracing Types
// -----------------------------------------------------------------------------

export interface SystemTelemetry {
  uptime_seconds: number;
  process_cpu_percent: number;
  process_memory_rss_bytes: number;
  process_memory_rss_mb: number;
  system_cpu_cores?: number;
  system_total_memory_mb: number;
  system_available_memory_mb: number;
  system_memory_used_percent: number;
}

export interface HttpMetrics {
  total_requests: number;
  avg_latency_ms: number;
  error_rate_pct: number;
  active_in_flight: number;
}

export interface ADKAgentMetrics {
  total_executions: number;
  by_role: Record<string, number>;
}

export interface RBACMetrics {
  allowed: number;
  denied: number;
  total_checks: number;
}

export interface VectorMetrics {
  total: number;
  by_db: Record<string, number>;
}

export interface LLMMetrics {
  total_calls: number;
}

export interface ObservabilitySummary {
  system: SystemTelemetry;
  http: HttpMetrics;
  adk_agents: ADKAgentMetrics;
  rbac: RBACMetrics;
  vector_searches: VectorMetrics;
  llm: LLMMetrics;
}

export interface SpanNode {
  span_id: string;
  parent_span_id?: string | null;
  name: string;
  start_time: number;
  end_time?: number | null;
  duration_ms: number;
  status: string;
  error_message?: string | null;
  attributes: Record<string, any>;
  children: SpanNode[];
}

export interface TraceSummaryItem {
  trace_id: string;
  request_id?: string | null;
  endpoint: string;
  start_time: number;
  duration_ms: number;
  status_code: number;
  has_error: boolean;
  user?: string | null;
  role?: string | null;
  span_count: number;
}

export interface TraceDetail extends TraceSummaryItem {
  root_span?: SpanNode | null;
}

export interface LogEntry {
  timestamp: string;
  level: string;
  logger: string;
  message: string;
  request_id?: string | null;
  trace_id?: string | null;
  span_id?: string | null;
  user?: string | null;
  role?: string | null;
  module?: string | null;
  line?: number | null;
  extra?: Record<string, any> | null;
  exception?: string | null;
}

export interface LogsResponse {
  total_returned: number;
  logs: LogEntry[];
}

export const api = {
  // 🔐 Token Storage
  getToken(): string | null {
    if (typeof window !== "undefined") {
      return localStorage.getItem("chatbot_token");
    }
    return null;
  },

  setToken(token: string): void {
    if (typeof window !== "undefined") {
      localStorage.setItem("chatbot_token", token);
    }
  },

  removeToken(): void {
    if (typeof window !== "undefined") {
      localStorage.removeItem("chatbot_token");
    }
  },

  // 🔐 Authentication
  async login(username: string, password: string):Promise<{ access_token: string; token_type: string; username: string; role: string }> {
    const res = await fetch(`${API_BASE_URL}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Invalid username or password");
    }
    return res.json();
  },

  async register(username: string, password: string, role: string) {
    const res = await fetch(`${API_BASE_URL}/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password, role }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Registration failed");
    }
    return res.json();
  },

  async logout(username: string) {
    try {
      await fetch(`${API_BASE_URL}/logout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username }),
      });
    } catch (e) {
      console.warn("Logout error:", e);
    }
  },

  async getMe(token: string) {
    const res = await fetch(`${API_BASE_URL}/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) throw new Error("Failed to authenticate token");
    return res.json();
  },

  // 💬 Chat & RAG
  async sendChat(
    query: string,
    role: string,
    token?: string | null,
    topK = 10
  ): Promise<ChatResponse> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${API_BASE_URL}/rag_chat`, {
      method: "POST",
      headers,
      body: JSON.stringify({ query, role, top_k: topK }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Server error (${res.status})`);
    }

    return res.json();
  },

  async getHistory(role: string, username?: string) {
    const params = new URLSearchParams({ role });
    if (username) params.append("username", username);
    const res = await fetch(`${API_BASE_URL}/history?${params.toString()}`);
    if (!res.ok) return { total_turns: 0, history: [] };
    return res.json();
  },

  async clearHistory(role: string, username?: string) {
    const params = new URLSearchParams({ role });
    if (username) params.append("username", username);
    const res = await fetch(`${API_BASE_URL}/clear_history?${params.toString()}`, {
      method: "POST",
    });
    return res.json();
  },

  // 📁 Vector Store Management
  async getVectorStatus(): Promise<VectorStatusResponse> {
    const res = await fetch(`${API_BASE_URL}/vector_status`);
    if (!res.ok) throw new Error("Failed to fetch vector status");
    return res.json();
  },

  async switchDb(dbType: "postgres" | "chromadb" | "faiss"): Promise<VectorStatusResponse> {
    const res = await fetch(`${API_BASE_URL}/switch_db?db_type=${dbType}`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(`Failed to switch to ${dbType}`);
    return res.json();
  },

  async buildVectors(dbType?: string, reset = true) {
    const res = await fetch(`${API_BASE_URL}/build_vectors`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ db_type: dbType, reset }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Failed to build vector index");
    }
    return res.json();
  },

  async getRoles() {
    const res = await fetch(`${API_BASE_URL}/roles`);
    if (!res.ok) return null;
    return res.json();
  },

  // 📄 Role Document Management & Upload
  async uploadDocument(
    file: File,
    role: string,
    autoIndex: boolean = true,
    token?: string
  ): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("role", role);
    formData.append("auto_index", String(autoIndex));

    const headers: Record<string, string> = {};
    const authToken = token || this.getToken();
    if (authToken) {
      headers["Authorization"] = `Bearer ${authToken}`;
    }

    const res = await fetch(`${API_BASE_URL}/api/v1/documents/upload`, {
      method: "POST",
      headers,
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Failed to upload document");
    }
    return res.json();
  },

  async listDocuments(token?: string, role?: string): Promise<RoleDocumentsSummary[]> {
    const headers: Record<string, string> = {};
    const authToken = token || this.getToken();
    if (authToken) {
      headers["Authorization"] = `Bearer ${authToken}`;
    }
    const query = role ? `?role=${encodeURIComponent(role)}` : "";
    const res = await fetch(`${API_BASE_URL}/api/v1/documents${query}`, {
      headers,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Failed to list documents");
    }
    return res.json();
  },

  async deleteDocument(role: string, filename: string, token?: string): Promise<DocumentDeleteResponse> {
    const headers: Record<string, string> = {};
    const authToken = token || this.getToken();
    if (authToken) {
      headers["Authorization"] = `Bearer ${authToken}`;
    }
    const res = await fetch(`${API_BASE_URL}/api/v1/documents/${encodeURIComponent(role)}/${encodeURIComponent(filename)}`, {
      method: "DELETE",
      headers,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Failed to delete document");
    }
    return res.json();
  },

  // 🏥 Health & System Info
  async getHealth() {
    try {
      const res = await fetch(`${API_BASE_URL}/health`);
      return res.ok;
    } catch {
      return false;
    }
  },

  async getSystemInfo(): Promise<SystemInfo | null> {
    try {
      const res = await fetch(`${API_BASE_URL}/info`);
      if (!res.ok) return null;
      return res.json();
    } catch {
      return null;
    }
  },

  // 📈 Observability & Telemetry APIs
  async getObservabilityMetrics(): Promise<ObservabilitySummary | null> {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/observability/metrics`);
      if (!res.ok) return null;
      return res.json();
    } catch {
      return null;
    }
  },

  async listTraces(limit: number = 30, minDurationMs?: number, hasError?: boolean): Promise<TraceSummaryItem[]> {
    try {
      const params = new URLSearchParams({ limit: String(limit) });
      if (minDurationMs !== undefined) params.append("min_duration_ms", String(minDurationMs));
      if (hasError !== undefined) params.append("has_error", String(hasError));

      const res = await fetch(`${API_BASE_URL}/api/v1/observability/traces?${params.toString()}`);
      if (!res.ok) return [];
      return res.json();
    } catch {
      return [];
    }
  },

  async getTraceDetail(traceId: string): Promise<TraceDetail | null> {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/observability/traces/${encodeURIComponent(traceId)}`);
      if (!res.ok) return null;
      return res.json();
    } catch {
      return null;
    }
  },

  async listLogs(
    limit: number = 60,
    level?: string,
    traceId?: string,
    search?: string
  ): Promise<LogsResponse | null> {
    try {
      const params = new URLSearchParams({ limit: String(limit) });
      if (level) params.append("level", level);
      if (traceId) params.append("trace_id", traceId);
      if (search) params.append("search", search);

      const res = await fetch(`${API_BASE_URL}/api/v1/observability/logs?${params.toString()}`);
      if (!res.ok) return null;
      return res.json();
    } catch {
      return null;
    }
  },

  async clearObservability(): Promise<{ status: string; message: string }> {
    const res = await fetch(`${API_BASE_URL}/api/v1/observability/clear`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to clear observability data");
    return res.json();
  },
};
