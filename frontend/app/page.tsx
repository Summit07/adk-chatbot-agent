"use client";

import { useState, useEffect } from "react";
import {
  Shield,
  Database,
  Layers,
  Sparkles,
  Bot,
  FileCheck2,
  Lock,
  ArrowRightLeft,
  KeyRound,
  ExternalLink,
  Zap,
  UploadCloud,
  FolderOpen,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { ChatInterface } from "@/components/ChatInterface";
import { AuthModal } from "@/components/AuthModal";
import { VectorDbModal } from "@/components/VectorDbModal";
import { RolePermissionsModal, ROLES_CONFIG } from "@/components/RolePermissionsModal";
import { DocumentUploadModal } from "@/components/DocumentUploadModal";
import { ObservabilityModal } from "@/components/ObservabilityModal";
import { api, UserSession, VectorStatusResponse, SystemInfo } from "@/lib/api";

export default function Home() {
  const [session, setSession] = useState<UserSession | null>(null);
  const [selectedRole, setSelectedRole] = useState("finance");
  const [vectorStatus, setVectorStatus] = useState<VectorStatusResponse | null>(null);
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);

  // Modals
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [vectorModalOpen, setVectorModalOpen] = useState(false);
  const [roleModalOpen, setRoleModalOpen] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [observabilityModalOpen, setObservabilityModalOpen] = useState(false);

  // Load backend status on mount
  const refreshStatus = async () => {
    try {
      const isOnline = await api.getHealth();
      setBackendOnline(isOnline);

      if (isOnline) {
        const [vs, info] = await Promise.all([
          api.getVectorStatus().catch(() => null),
          api.getSystemInfo().catch(() => null),
        ]);
        if (vs) setVectorStatus(vs);
        if (info) setSystemInfo(info);
      }
    } catch {
      setBackendOnline(false);
    }
  };

  useEffect(() => {
    refreshStatus();
    const interval = setInterval(refreshStatus, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleLoginSuccess = (userSession: UserSession) => {
    setSession(userSession);
    setSelectedRole(userSession.role);
  };

  const handleLogout = async () => {
    if (session) {
      await api.logout(session.username);
    }
    setSession(null);
  };

  const activeDb = vectorStatus?.active_vector_db || "postgres";
  const totalChunks = vectorStatus?.roles
    ? Object.values(vectorStatus.roles).reduce((acc, r) => acc + r.chunks_count, 0)
    : 396;

  const currentRoleInfo =
    ROLES_CONFIG.find((r) => r.role === selectedRole) || ROLES_CONFIG[1];

  return (
    <div className="flex min-h-screen flex-col">
      {/* Navbar */}
      <Navbar
        session={session}
        selectedRole={selectedRole}
        onSelectRole={setSelectedRole}
        vectorStatus={vectorStatus}
        backendOnline={backendOnline}
        onOpenAuth={() => setAuthModalOpen(true)}
        onLogout={handleLogout}
        onOpenVectorModal={() => setVectorModalOpen(true)}
        onOpenRoleModal={() => setRoleModalOpen(true)}
        onOpenUploadModal={() => setUploadModalOpen(true)}
        onOpenObservability={() => setObservabilityModalOpen(true)}
      />

      {/* Main Container */}
      <main className="mx-auto flex w-full max-w-7xl flex-1 flex-col p-4 sm:p-6 lg:p-8 space-y-6">
        {/* Top Hero / Info Banner */}
        <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-white/70 p-6 shadow-xl backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60 gradient-border">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/20 bg-indigo-50/70 px-3 py-1 text-xs font-semibold text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-950/40 dark:text-indigo-300">
                <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
                <span>Enterprise Role-Based Access Control</span>
              </div>
              <h1 className="mt-2 text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
                Intelligent Internal <span className="gradient-text">AI Assistant</span>
              </h1>
              <p className="mt-1 text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-2xl">
                ChatBot strictly enforces department permission boundaries. Data is retrieved
                via <strong>{activeDb.toUpperCase()}</strong> and grounded in official records.
              </p>
            </div>

            {/* Quick Metrics Cards */}
            <div className="flex flex-wrap items-center gap-3">
              {/* Active Vector DB Metric */}
              <button
                onClick={() => setVectorModalOpen(true)}
                className="flex items-center gap-2.5 rounded-2xl border border-slate-200 bg-white/90 p-3 text-left shadow-sm hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-800/80 transition-all"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
                  <Database className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-[10px] font-medium text-slate-500 uppercase tracking-wider">
                    Vector DB
                  </div>
                  <div className="text-xs font-bold text-slate-900 dark:text-white capitalize flex items-center gap-1">
                    {activeDb}
                    <ArrowRightLeft className="h-3 w-3 text-slate-400" />
                  </div>
                </div>
              </button>

              {/* Total Chunks Metric */}
              <div className="flex items-center gap-2.5 rounded-2xl border border-slate-200 bg-white/90 p-3 shadow-sm dark:border-slate-800 dark:bg-slate-800/80">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-500/10 text-purple-600 dark:text-purple-400">
                  <Layers className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-[10px] font-medium text-slate-500 uppercase tracking-wider">
                    Indexed Chunks
                  </div>
                  <div className="text-xs font-bold text-slate-900 dark:text-white">
                    {totalChunks} Docs
                  </div>
                </div>
              </div>

              {/* Current Role Scope Metric */}
              <button
                onClick={() => setRoleModalOpen(true)}
                className="flex items-center gap-2.5 rounded-2xl border border-slate-200 bg-white/90 p-3 text-left shadow-sm hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-800/80 transition-all"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
                  <Shield className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-[10px] font-medium text-slate-500 uppercase tracking-wider">
                    Active Scope
                  </div>
                  <div className="text-xs font-bold text-slate-900 dark:text-white capitalize truncate max-w-[100px]">
                    {selectedRole}
                  </div>
                </div>
              </button>
            </div>
          </div>
        </section>

        {/* Workspace Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-[580px]">
          {/* Left Column: ChatBot Chat Window (8 cols) */}
          <div className="lg:col-span-8 h-[600px] sm:h-[650px]">
            <ChatInterface
              selectedRole={selectedRole}
              session={session}
              onOpenRoleModal={() => setRoleModalOpen(true)}
            />
          </div>

          {/* Right Column: RBAC Info & Quick Controls (4 cols) */}
          <div className="lg:col-span-4 flex flex-col space-y-4">
            {/* Active Scope Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white/70 p-5 shadow-lg backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <Shield className="h-4 w-4 text-indigo-500" />
                  Current Access Permission
                </span>
                <span
                  className={`rounded-md border px-2 py-0.5 text-[10px] font-bold ${currentRoleInfo.badgeColor}`}
                >
                  {currentRoleInfo.name}
                </span>
              </div>

              <div className="mt-3 rounded-xl bg-slate-50/80 p-3 text-xs dark:bg-slate-800/50">
                <div className="font-semibold text-slate-800 dark:text-slate-200">
                  Authorized Scope:
                </div>
                <div className="mt-0.5 text-slate-600 dark:text-slate-400 text-[11px] leading-relaxed">
                  {currentRoleInfo.description}
                </div>
              </div>

              <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500">
                <span className="flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-medium">
                  <FileCheck2 className="h-3.5 w-3.5" /> Department files unlocked
                </span>
                <button
                  onClick={() => setRoleModalOpen(true)}
                  className="font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                >
                  View Matrix
                </button>
              </div>
            </div>

            {/* Vector DB Switcher Widget */}
            <div className="rounded-2xl border border-slate-200/80 bg-white/70 p-5 shadow-lg backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <Database className="h-4 w-4 text-cyan-500" />
                  Vector Database Engine
                </span>
                <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[10px] font-bold text-indigo-600 dark:bg-indigo-950/50 dark:text-indigo-400 uppercase">
                  {activeDb}
                </span>
              </div>

              <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-3">
                Postgres (Primary) • ChromaDB (Secondary) • FAISS (Tertiary)
              </p>

              <div className="grid grid-cols-3 gap-2">
                <button
                  onClick={() => api.switchDb("postgres").then(refreshStatus)}
                  className={`rounded-xl border p-2.5 text-center text-xs font-semibold transition-all ${
                    activeDb === "postgres"
                      ? "border-emerald-500 bg-emerald-50/80 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300 shadow-sm"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-300"
                  }`}
                >
                  Postgres
                  <span className="block text-[9px] font-normal text-slate-400">
                    Primary
                  </span>
                </button>

                <button
                  onClick={() => api.switchDb("chromadb").then(refreshStatus)}
                  className={`rounded-xl border p-2.5 text-center text-xs font-semibold transition-all ${
                    activeDb === "chromadb"
                      ? "border-indigo-500 bg-indigo-50/80 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 shadow-sm"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-300"
                  }`}
                >
                  ChromaDB
                  <span className="block text-[9px] font-normal text-slate-400">
                    Secondary
                  </span>
                </button>

                <button
                  onClick={() => api.switchDb("faiss").then(refreshStatus)}
                  className={`rounded-xl border p-2.5 text-center text-xs font-semibold transition-all ${
                    activeDb === "faiss"
                      ? "border-indigo-500 bg-indigo-50/80 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 shadow-sm"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-300"
                  }`}
                >
                  FAISS
                  <span className="block text-[9px] font-normal text-slate-400">
                    Tertiary
                  </span>
                </button>
              </div>

              <button
                onClick={() => setVectorModalOpen(true)}
                className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 py-2 text-center text-[11px] font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                Inspect Collection Counts & Index
              </button>
            </div>

            {/* Department Knowledge Base & Upload Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white/70 p-5 shadow-lg backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <UploadCloud className="h-4 w-4 text-emerald-500" />
                  Department Documents
                </span>
                <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-400">
                  RBAC Active
                </span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-3">
                Upload Markdown (.md) or CSV records directly to your permitted department knowledge base.
              </p>
              <button
                onClick={() => setUploadModalOpen(true)}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 py-2 text-center text-xs font-semibold text-white shadow-md shadow-emerald-500/20 hover:from-emerald-700 hover:to-teal-700 transition-all"
              >
                <UploadCloud className="h-3.5 w-3.5" />
                <span>Upload & Manage Documents</span>
              </button>
            </div>

            {/* Quick Demo Credentials Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white/70 p-5 shadow-lg backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <KeyRound className="h-4 w-4 text-purple-500" />
                  Test Credentials
                </span>
                {!session && (
                  <button
                    onClick={() => setAuthModalOpen(true)}
                    className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                  >
                    Quick Sign In
                  </button>
                )}
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-2">
                Default password for all accounts: <code className="font-mono text-indigo-500">password123</code>
              </p>
              <div className="space-y-1 text-[11px] font-mono text-slate-600 dark:text-slate-400">
                <div className="flex justify-between">
                  <span>admin</span>
                  <span className="text-purple-600 dark:text-purple-400">c-suite</span>
                </div>
                <div className="flex justify-between">
                  <span>finance_user</span>
                  <span className="text-emerald-600 dark:text-emerald-400">finance</span>
                </div>
                <div className="flex justify-between">
                  <span>hr_user</span>
                  <span className="text-blue-600 dark:text-blue-400">hr</span>
                </div>
                <div className="flex justify-between">
                  <span>eng_user</span>
                  <span className="text-cyan-600 dark:text-cyan-400">engineering</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Modals */}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onLoginSuccess={handleLoginSuccess}
      />
      <VectorDbModal
        isOpen={vectorModalOpen}
        onClose={() => setVectorModalOpen(false)}
        vectorStatus={vectorStatus}
        onRefreshStatus={refreshStatus}
      />
      <RolePermissionsModal
        isOpen={roleModalOpen}
        onClose={() => setRoleModalOpen(false)}
        currentRole={selectedRole}
      />
      <DocumentUploadModal
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        session={session}
        currentRole={selectedRole}
        onOpenAuth={() => setAuthModalOpen(true)}
        onUploadSuccess={refreshStatus}
      />
      <ObservabilityModal
        isOpen={observabilityModalOpen}
        onClose={() => setObservabilityModalOpen(false)}
      />
    </div>
  );
}
