"use client";

import { useState } from "react";
import { X, Database, RefreshCw, CheckCircle2, Layers, AlertCircle, ArrowRightLeft } from "lucide-react";
import { api, VectorStatusResponse } from "@/lib/api";

interface VectorDbModalProps {
  isOpen: boolean;
  onClose: () => void;
  vectorStatus: VectorStatusResponse | null;
  onRefreshStatus: () => Promise<void>;
}

export function VectorDbModal({
  isOpen,
  onClose,
  vectorStatus,
  onRefreshStatus,
}: VectorDbModalProps) {
  const [switching, setSwitching] = useState(false);
  const [building, setBuilding] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  if (!isOpen) return null;

  const activeDb = vectorStatus?.active_vector_db || "postgres";

  const handleSwitchDb = async (targetDb: "postgres" | "chromadb" | "faiss") => {
    if (targetDb === activeDb) return;
    setSwitching(true);
    setMessage(null);
    try {
      await api.switchDb(targetDb);
      await onRefreshStatus();
      setMessage({
        type: "success",
        text: `Successfully switched active vector store to ${targetDb.toUpperCase()}!`,
      });
    } catch (err: any) {
      setMessage({
        type: "error",
        text: err.message || "Failed to switch vector database",
      });
    } finally {
      setSwitching(false);
    }
  };

  const handleRebuild = async () => {
    setBuilding(true);
    setMessage(null);
    try {
      const res = await api.buildVectors(activeDb, true);
      await onRefreshStatus();
      setMessage({
        type: "success",
        text: `Rebuilt ${res.total_chunks} chunks across ${res.total_roles_processed} roles in ${activeDb.toUpperCase()}!`,
      });
    } catch (err: any) {
      setMessage({
        type: "error",
        text: err.message || "Failed to rebuild vector index",
      });
    } finally {
      setBuilding(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[85vh] overflow-hidden rounded-2xl border border-slate-200/80 bg-white/95 shadow-2xl backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900/95 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200/80 px-6 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                Vector Store Engine & Knowledge Base
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Postgres (Primary) • ChromaDB (Secondary) • FAISS (Tertiary)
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

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {message && (
            <div
              className={`flex items-start gap-2.5 rounded-xl border p-3 text-xs ${
                message.type === "success"
                  ? "border-emerald-500/20 bg-emerald-50 text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-950/30 dark:text-emerald-300"
                  : "border-red-500/20 bg-red-50 text-red-800 dark:border-red-500/30 dark:bg-red-950/30 dark:text-red-300"
              }`}
            >
              {message.type === "success" ? (
                <CheckCircle2 className="h-4 w-4 flex-shrink-0 text-emerald-500 mt-0.5" />
              ) : (
                <AlertCircle className="h-4 w-4 flex-shrink-0 text-red-500 mt-0.5" />
              )}
              <span>{message.text}</span>
            </div>
          )}

          {/* Selector Cards (3 options: Postgres, ChromaDB, FAISS) */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {/* PostgreSQL Card */}
            <button
              type="button"
              onClick={() => handleSwitchDb("postgres")}
              disabled={switching || building}
              className={`relative rounded-xl border p-4 text-left transition-all ${
                activeDb === "postgres"
                  ? "border-emerald-500 bg-gradient-to-br from-emerald-50/80 to-teal-50/50 shadow-md dark:border-emerald-500 dark:from-emerald-950/30 dark:to-teal-950/20"
                  : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white text-sm">
                  PostgreSQL
                </span>
                <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-bold text-emerald-600 dark:text-emerald-400">
                  Primary
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Native <code className="text-[10px] font-mono">pgvector</code> in <code className="text-[10px] font-mono">document_chunks</code> table
              </p>
              {activeDb === "postgres" && (
                <div className="mt-3 flex items-center gap-1.5 text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Currently Active
                </div>
              )}
            </button>

            {/* ChromaDB Card */}
            <button
              type="button"
              onClick={() => handleSwitchDb("chromadb")}
              disabled={switching || building}
              className={`relative rounded-xl border p-4 text-left transition-all ${
                activeDb === "chromadb"
                  ? "border-indigo-500 bg-gradient-to-br from-indigo-50/80 to-purple-50/50 shadow-md dark:border-indigo-500 dark:from-indigo-950/30 dark:to-purple-950/20"
                  : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white text-sm">
                  ChromaDB
                </span>
                <span className="rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-bold text-indigo-600 dark:text-indigo-400">
                  Secondary
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Persistent collection storage in <code className="text-[10px] font-mono">chroma_db/</code>
              </p>
              {activeDb === "chromadb" && (
                <div className="mt-3 flex items-center gap-1.5 text-xs font-semibold text-indigo-600 dark:text-indigo-400">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Currently Active
                </div>
              )}
            </button>

            {/* FAISS Card */}
            <button
              type="button"
              onClick={() => handleSwitchDb("faiss")}
              disabled={switching || building}
              className={`relative rounded-xl border p-4 text-left transition-all ${
                activeDb === "faiss"
                  ? "border-indigo-500 bg-gradient-to-br from-indigo-50/80 to-purple-50/50 shadow-md dark:border-indigo-500 dark:from-indigo-950/30 dark:to-purple-950/20"
                  : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white text-sm">
                  FAISS
                </span>
                <span className="rounded-full bg-slate-500/10 px-2 py-0.5 text-[10px] font-bold text-slate-600 dark:text-slate-400">
                  Tertiary
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Vector embeddings index in <code className="text-[10px] font-mono">faiss_vectors/</code>
              </p>
              {activeDb === "faiss" && (
                <div className="mt-3 flex items-center gap-1.5 text-xs font-semibold text-indigo-600 dark:text-indigo-400">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Currently Active
                </div>
              )}
            </button>
          </div>

          {/* Department Breakdown */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 dark:border-slate-800 dark:bg-slate-800/30">
            <h3 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2.5 flex items-center gap-1.5">
              <Layers className="h-3.5 w-3.5 text-indigo-500" />
              Indexed Chunks per Role in {activeDb.toUpperCase()}
            </h3>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {vectorStatus?.roles &&
                Object.entries(vectorStatus.roles).map(([role, status]) => (
                  <div
                    key={role}
                    className="rounded-lg border border-slate-200/80 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900/60"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        {role}
                      </span>
                      <span
                        className={`h-2 w-2 rounded-full ${
                          status.ready ? "bg-emerald-500" : "bg-slate-300 dark:bg-slate-700"
                        }`}
                      />
                    </div>
                    <div className="mt-1 text-sm font-bold text-slate-900 dark:text-white">
                      {status.chunks_count}{" "}
                      <span className="text-[10px] font-normal text-slate-500">chunks</span>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="border-t border-slate-200/80 bg-slate-50/80 px-6 py-4 dark:border-slate-800 dark:bg-slate-950/60 flex items-center justify-between">
          <button
            onClick={handleRebuild}
            disabled={building || switching}
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 hover:text-indigo-600 disabled:opacity-50 dark:border-slate-800 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${building ? "animate-spin" : ""}`} />
            {building ? "Indexing documents..." : "Re-index Active DB"}
          </button>

          <button
            onClick={onClose}
            className="rounded-xl bg-indigo-600 px-5 py-2 text-xs font-semibold text-white shadow-md hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-600"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
