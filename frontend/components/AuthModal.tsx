"use client";

import { useState } from "react";
import { X, Lock, User, UserPlus, KeyRound, CheckCircle2, AlertCircle, Sparkles } from "lucide-react";
import { api, UserSession } from "@/lib/api";

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onLoginSuccess: (session: UserSession) => void;
}

const DEMO_USERS = [
  { username: "admin", role: "c-suite", label: "C-Suite Admin", icon: "🏢" },
  { username: "finance_user", role: "finance", label: "Finance Analyst", icon: "💰" },
  { username: "hr_user", role: "hr", label: "HR Specialist", icon: "👥" },
  { username: "eng_user", role: "engineering", label: "DevOps Engineer", icon: "⚙️" },
  { username: "mkt_user", role: "marketing", label: "Marketing Lead", icon: "📢" },
  { username: "emp_user", role: "employee", label: "Employee", icon: "🧑‍💼" },
];

export function AuthModal({ isOpen, onClose, onLoginSuccess }: AuthModalProps) {
  const [tab, setTab] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("finance");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleDemoFill = async (demoUsername: string) => {
    setUsername(demoUsername);
    setPassword("password123");
    setError(null);
    setLoading(true);
    try {
      const res = await api.login(demoUsername, "password123");
      onLoginSuccess({
        username: res.username,
        role: res.role,
        token: res.access_token,
      });
      onClose();
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setLoading(true);

    try {
      if (tab === "login") {
        const res = await api.login(username, password);
        onLoginSuccess({
          username: res.username,
          role: res.role,
          token: res.access_token,
        });
        onClose();
      } else {
        const res = await api.register(username, password, role);
        setSuccessMsg(res.message || "Registration successful! Please login.");
        setTab("login");
      }
    } catch (err: any) {
      setError(err.message || "Authentication error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-md overflow-hidden rounded-2xl border border-slate-200/80 bg-white/95 shadow-2xl backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900/95 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200/80 px-6 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              <KeyRound className="h-4 w-4" />
            </div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              {tab === "login" ? "Sign In to ChatBot" : "Create Account"}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Tab switcher */}
        <div className="flex border-b border-slate-200/80 bg-slate-50/50 p-1 dark:border-slate-800 dark:bg-slate-950/40">
          <button
            onClick={() => {
              setTab("login");
              setError(null);
            }}
            className={`flex-1 rounded-xl py-2 text-xs font-semibold transition-all ${
              tab === "login"
                ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-800 dark:text-white"
                : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
            }`}
          >
            Sign In
          </button>
          <button
            onClick={() => {
              setTab("register");
              setError(null);
            }}
            className={`flex-1 rounded-xl py-2 text-xs font-semibold transition-all ${
              tab === "register"
                ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-800 dark:text-white"
                : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
            }`}
          >
            Register
          </button>
        </div>

        <div className="p-6 space-y-4">
          {/* Quick Demo Login Grid */}
          {tab === "login" && (
            <div>
              <label className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 flex items-center gap-1 mb-2">
                <Sparkles className="h-3 w-3 text-indigo-500" />
                Quick One-Click Demo Logins
              </label>
              <div className="grid grid-cols-2 gap-1.5">
                {DEMO_USERS.map((u) => (
                  <button
                    key={u.username}
                    type="button"
                    onClick={() => handleDemoFill(u.username)}
                    disabled={loading}
                    className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50/70 p-2 text-left hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-indigo-500/50 transition-all text-xs"
                  >
                    <span>{u.icon}</span>
                    <div className="overflow-hidden">
                      <div className="font-semibold truncate text-slate-800 dark:text-slate-200">
                        {u.label}
                      </div>
                      <div className="text-[10px] text-slate-500 uppercase">
                        {u.role}
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-red-500/20 bg-red-50 p-2.5 text-xs text-red-700 dark:border-red-500/30 dark:bg-red-950/30 dark:text-red-300">
              <AlertCircle className="h-4 w-4 flex-shrink-0 text-red-500" />
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-500/20 bg-emerald-50 p-2.5 text-xs text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-950/30 dark:text-emerald-300">
              <CheckCircle2 className="h-4 w-4 flex-shrink-0 text-emerald-500" />
              <span>{successMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                Username
              </label>
              <div className="relative mt-1">
                <User className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. finance_user"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-400 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-800/80 dark:text-white"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                Password
              </label>
              <div className="relative mt-1">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-400 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-800/80 dark:text-white"
                />
              </div>
            </div>

            {tab === "register" && (
              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  Assign Department Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-200 bg-white py-2 px-3 text-xs text-slate-900 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-800/80 dark:text-white"
                >
                  <option value="finance">💰 Finance</option>
                  <option value="hr">👥 Human Resources</option>
                  <option value="engineering">⚙️ Engineering & DevOps</option>
                  <option value="marketing">📢 Marketing & Growth</option>
                  <option value="c-suite">🏢 C-Level Executive (Full Access)</option>
                  <option value="employee">🧑‍💼 General Employee</option>
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="mt-2 w-full rounded-xl bg-gradient-to-r from-indigo-600 via-purple-600 to-indigo-700 py-2.5 text-xs font-semibold text-white shadow-md hover:from-indigo-500 hover:to-indigo-600 disabled:opacity-50 transition-all flex items-center justify-center gap-1.5"
            >
              {loading ? (
                <div className="h-4 w-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : tab === "login" ? (
                "Sign In"
              ) : (
                "Create Account"
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
