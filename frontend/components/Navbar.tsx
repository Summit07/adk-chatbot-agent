"use client";

import { useState } from "react";
import {
  Bot,
  Shield,
  Database,
  User,
  LogOut,
  ChevronDown,
  Activity,
  Layers,
  Sparkles,
  ExternalLink,
  UploadCloud,
} from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import { UserSession, VectorStatusResponse } from "@/lib/api";

interface NavbarProps {
  session: UserSession | null;
  selectedRole: string;
  onSelectRole: (role: string) => void;
  vectorStatus: VectorStatusResponse | null;
  backendOnline: boolean;
  onOpenAuth: () => void;
  onLogout: () => void;
  onOpenVectorModal: () => void;
  onOpenRoleModal: () => void;
  onOpenUploadModal: () => void;
  onOpenObservability: () => void;
}

const ROLES = [
  { id: "finance", label: "Finance", icon: "💰" },
  { id: "hr", label: "Human Resources", icon: "👥" },
  { id: "engineering", label: "Engineering", icon: "⚙️" },
  { id: "marketing", label: "Marketing", icon: "📢" },
  { id: "c-suite", label: "C-Level Exec", icon: "🏢" },
  { id: "employee", label: "Employee", icon: "🧑‍💼" },
];

export function Navbar({
  session,
  selectedRole,
  onSelectRole,
  vectorStatus,
  backendOnline,
  onOpenAuth,
  onLogout,
  onOpenVectorModal,
  onOpenRoleModal,
  onOpenUploadModal,
  onOpenObservability,
}: NavbarProps) {
  const [roleDropdownOpen, setRoleDropdownOpen] = useState(false);
  const activeDb = vectorStatus?.active_vector_db || "postgres";

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200/80 bg-white/75 backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-950/75">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Left: Brand Logo & Title */}
        <div className="flex items-center gap-3">
          <div className="relative flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-cyan-500 p-0.5 shadow-lg shadow-indigo-500/20">
            <div className="flex h-full w-full items-center justify-center rounded-[14px] bg-white dark:bg-slate-950">
              <Bot className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">
                Chat<span className="gradient-text font-black">Bot</span>
              </span>
              <span className="rounded-md border border-indigo-500/30 bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-600 dark:bg-indigo-950/50 dark:text-indigo-400">
                RBAC AI
              </span>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
              <span
                className={`inline-block h-1.5 w-1.5 rounded-full ${
                  backendOnline
                    ? "bg-emerald-500 animate-pulse"
                    : "bg-amber-500"
                }`}
              />
              {backendOnline ? "FastAPI Online" : "Checking Backend..."}
            </p>
          </div>
        </div>

        {/* Center: Quick Controls (Vector DB & Role Info) */}
        <div className="hidden md:flex items-center gap-2.5">
          {/* Vector DB Switcher Pill */}
          <button
            onClick={onOpenVectorModal}
            title="Click to view and switch Vector Database"
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white/60 px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm backdrop-blur-md transition-all hover:border-indigo-400 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300 dark:hover:border-slate-700"
          >
            <Database className="h-3.5 w-3.5 text-cyan-500" />
            <span>DB:</span>
            <span className="font-bold text-indigo-600 dark:text-indigo-400 uppercase">
              {activeDb}
            </span>
            <span className="text-[10px] rounded-full bg-slate-100 px-1.5 py-0.2 text-slate-500 dark:bg-slate-800 dark:text-slate-400">
              {activeDb === "postgres" ? "Primary" : activeDb === "chromadb" ? "Secondary" : "Tertiary"}
            </span>
          </button>

          {/* RBAC Matrix Guide */}
          <button
            onClick={onOpenRoleModal}
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white/60 px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm backdrop-blur-md transition-all hover:border-indigo-400 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300 dark:hover:border-slate-700"
          >
            <Shield className="h-3.5 w-3.5 text-purple-500" />
            <span>RBAC Matrix</span>
          </button>

          {/* Upload Documents Button */}
          <button
            onClick={onOpenUploadModal}
            title="Upload and index departmental knowledge documents"
            className="flex items-center gap-1.5 rounded-xl border border-emerald-500/30 bg-emerald-50/60 px-3 py-1.5 text-xs font-semibold text-emerald-700 shadow-sm backdrop-blur-md transition-all hover:bg-emerald-100/80 hover:border-emerald-500 dark:border-emerald-900/50 dark:bg-emerald-950/40 dark:text-emerald-300 dark:hover:bg-emerald-950/70"
          >
            <UploadCloud className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>Upload Docs</span>
          </button>

          {/* Observability & Telemetry Center */}
          <button
            onClick={onOpenObservability}
            title="Open Observability, Distributed Tracing & Metrics Dashboard"
            className="flex items-center gap-1.5 rounded-xl border border-cyan-500/30 bg-cyan-50/60 px-3 py-1.5 text-xs font-semibold text-cyan-800 shadow-sm backdrop-blur-md transition-all hover:bg-cyan-100/80 hover:border-cyan-500 dark:border-cyan-900/50 dark:bg-cyan-950/40 dark:text-cyan-300 dark:hover:bg-cyan-950/70"
          >
            <Activity className="h-3.5 w-3.5 text-cyan-600 dark:text-cyan-400 animate-pulse" />
            <span>Telemetry</span>
            <span className="rounded-full bg-cyan-200/60 dark:bg-cyan-900/60 px-1.5 py-0.2 text-[9px] font-bold text-cyan-700 dark:text-cyan-300">
              Live
            </span>
          </button>

          {/* Swagger UI link */}
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 rounded-xl border border-slate-200 bg-white/60 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:text-indigo-600 shadow-sm dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-400 dark:hover:text-indigo-400"
          >
            <span>Swagger</span>
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        {/* Right: Role Selector, Theme, Auth */}
        <div className="flex items-center gap-2">
          {/* Active Query Role Selector */}
          <div className="relative">
            <button
              onClick={() => setRoleDropdownOpen(!roleDropdownOpen)}
              className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white/80 px-3 py-1.5 text-xs font-semibold text-slate-800 shadow-sm backdrop-blur-md hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-200"
            >
              <span className="text-sm">
                {ROLES.find((r) => r.id === selectedRole)?.icon || "👤"}
              </span>
              <span className="capitalize">{selectedRole}</span>
              <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
            </button>

            {roleDropdownOpen && (
              <div className="absolute right-0 mt-2 w-48 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900 z-50 animate-fade-in">
                <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Select Scope Role
                </div>
                {ROLES.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => {
                      onSelectRole(r.id);
                      setRoleDropdownOpen(false);
                    }}
                    className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-all ${
                      selectedRole === r.id
                        ? "bg-indigo-50 text-indigo-600 dark:bg-indigo-950/40 dark:text-indigo-400 font-semibold"
                        : "text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                    }`}
                  >
                    <span>{r.icon}</span>
                    <span>{r.label}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Theme Toggle */}
          <ThemeToggle />

          {/* Auth Button / Profile */}
          {session ? (
            <div className="flex items-center gap-1.5 rounded-xl border border-indigo-500/20 bg-indigo-50/60 p-1 pl-2.5 pr-1.5 text-xs dark:border-indigo-500/30 dark:bg-indigo-950/40">
              <span className="font-semibold text-indigo-700 dark:text-indigo-300 truncate max-w-[90px]">
                {session.username}
              </span>
              <button
                onClick={onLogout}
                title="Log out"
                className="rounded-lg p-1 text-slate-400 hover:bg-white hover:text-red-500 dark:hover:bg-slate-800 transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 px-3.5 py-2 text-xs font-semibold text-white shadow-md shadow-indigo-500/20 hover:from-indigo-500 hover:to-purple-500 transition-all"
            >
              <User className="h-3.5 w-3.5" />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
