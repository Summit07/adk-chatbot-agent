"use client";

import { X, Shield, Check, Lock, Info } from "lucide-react";

interface RolePermissionsModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentRole?: string;
}

export const ROLES_CONFIG = [
  {
    role: "c-suite",
    name: "C-Level Executive",
    badgeColor: "bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/20",
    scope: "Full Enterprise Access",
    description: "Unrestricted access across all company divisions: Finance, HR, Engineering, Marketing, General.",
    sampleQuery: "Provide a comprehensive high-level financial and operational summary across departments.",
  },
  {
    role: "finance",
    name: "Finance Department",
    badgeColor: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20",
    scope: "Financial Data & Reports",
    description: "Budget allocations, revenue, quarterly financial reports, statements, general employee policies.",
    sampleQuery: "What was our quarterly revenue performance reported?",
  },
  {
    role: "hr",
    name: "Human Resources",
    badgeColor: "bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20",
    scope: "HR & Employee Directory",
    description: "Employee records, attendance records, leave balances, compensation, and handbook.",
    sampleQuery: "Who has the highest leave balance left this year?",
  },
  {
    role: "engineering",
    name: "Engineering & DevOps",
    badgeColor: "bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border-cyan-500/20",
    scope: "Technical Architecture & CI/CD",
    description: "DevOps pipelines, cloud infrastructure blueprints, microservice architecture, release notes.",
    sampleQuery: "Explain our current CI/CD pipeline and deployment architecture.",
  },
  {
    role: "marketing",
    name: "Marketing & Growth",
    badgeColor: "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20",
    scope: "Campaigns & Market Reports",
    description: "Quarterly marketing reports (Q1-Q4), campaign analytics, lead conversion metrics.",
    sampleQuery: "What were our primary marketing campaign metrics in Q4 2024?",
  },
  {
    role: "employee",
    name: "General Employee",
    badgeColor: "bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20",
    scope: "Employee Handbook & FAQs",
    description: "Company policies, holidays, code of conduct, onboarding guidelines, general benefits.",
    sampleQuery: "Where can I check the company leave policy and standard working hours?",
  },
];

export function RolePermissionsModal({
  isOpen,
  onClose,
  currentRole,
}: RolePermissionsModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[85vh] overflow-hidden rounded-2xl border border-slate-200/80 bg-white/95 shadow-2xl backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900/95 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200/80 px-6 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                Role-Based Access Control (RBAC) Matrix
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Department data boundaries strictly enforced by ChatBot RAG
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content list */}
        <div className="flex-1 overflow-y-auto p-6 space-y-3.5">
          {ROLES_CONFIG.map((item) => {
            const isCurrent =
              currentRole?.toLowerCase().trim() === item.role.toLowerCase().trim();

            return (
              <div
                key={item.role}
                className={`relative rounded-xl border p-4 transition-all ${
                  isCurrent
                    ? "border-indigo-500/60 bg-indigo-50/50 dark:border-indigo-500/40 dark:bg-indigo-950/20 shadow-sm"
                    : "border-slate-200 bg-white dark:border-slate-800/80 dark:bg-slate-800/40 hover:border-slate-300 dark:hover:border-slate-700"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold ${item.badgeColor}`}
                    >
                      {item.name}
                    </span>
                    {isCurrent && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-indigo-600 px-2 py-0.5 text-[10px] font-bold text-white uppercase tracking-wider">
                        Active Role
                      </span>
                    )}
                  </div>
                  <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    {item.scope}
                  </span>
                </div>

                <p className="mt-2 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {item.description}
                </p>

                <div className="mt-2.5 rounded-lg bg-slate-100/70 dark:bg-slate-900/60 p-2 text-[11px] text-slate-600 dark:text-slate-400 flex items-center gap-1.5">
                  <Info className="h-3.5 w-3.5 text-indigo-500 flex-shrink-0" />
                  <span>
                    <strong className="text-slate-700 dark:text-slate-300">
                      Sample Query:
                    </strong>{" "}
                    &ldquo;{item.sampleQuery}&rdquo;
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="border-t border-slate-200/80 bg-slate-50/80 px-6 py-3.5 dark:border-slate-800 dark:bg-slate-950/60 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span className="flex items-center gap-1">
            <Lock className="h-3.5 w-3.5 text-amber-500" /> Queries outside assigned roles are blocked automatically.
          </span>
          <button
            onClick={onClose}
            className="rounded-lg bg-slate-900 px-4 py-1.5 font-medium text-white hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700"
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}
