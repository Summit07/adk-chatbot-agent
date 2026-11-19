"use client";

import { useState, useEffect, useRef } from "react";
import {
  X,
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertCircle,
  Trash2,
  RefreshCw,
  FolderOpen,
  Layers,
  Shield,
  FileCheck2,
  Lock,
} from "lucide-react";
import {
  api,
  UserSession,
  RoleDocumentsSummary,
  DocumentItem,
  DocumentUploadResponse,
} from "@/lib/api";

interface DocumentUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  session: UserSession | null;
  currentRole: string;
  onOpenAuth: () => void;
  onUploadSuccess?: () => void;
}

const DEPARTMENT_ROLES = [
  { id: "finance", label: "Finance", icon: "💰", color: "text-emerald-500" },
  { id: "hr", label: "Human Resources", icon: "👥", color: "text-blue-500" },
  { id: "engineering", label: "Engineering", icon: "⚙️", color: "text-cyan-500" },
  { id: "marketing", label: "Marketing", icon: "📢", color: "text-pink-500" },
  { id: "general", label: "General & Policies", icon: "🏢", color: "text-amber-500" },
];

export function DocumentUploadModal({
  isOpen,
  onClose,
  session,
  currentRole,
  onOpenAuth,
  onUploadSuccess,
}: DocumentUploadModalProps) {
  const [activeTab, setActiveTab] = useState<"upload" | "manage">("upload");
  const [selectedTargetRole, setSelectedTargetRole] = useState<string>("general");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [autoIndex, setAutoIndex] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<DocumentUploadResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Manage documents state
  const [documentsData, setDocumentsData] = useState<RoleDocumentsSummary[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [deletingFile, setDeletingFile] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Determine permitted target roles according to session role
  const userRole = session?.role?.toLowerCase() || currentRole.toLowerCase();

  const getAllowedRoles = (): string[] => {
    if (userRole === "c-suite") {
      return ["finance", "hr", "engineering", "marketing", "general"];
    }
    if (userRole === "finance") return ["finance", "general"];
    if (userRole === "hr") return ["hr", "general"];
    if (userRole === "engineering") return ["engineering", "general"];
    if (userRole === "marketing") return ["marketing", "general"];
    return ["general"];
  };

  const allowedRoles = getAllowedRoles();

  // Set default target role on open or session change
  useEffect(() => {
    if (allowedRoles.includes(userRole)) {
      setSelectedTargetRole(userRole);
    } else {
      setSelectedTargetRole(allowedRoles[0] || "general");
    }
  }, [userRole, isOpen]);

  // Load documents when opening the manage tab
  const fetchDocuments = async () => {
    if (!session?.token) return;
    setLoadingDocs(true);
    try {
      const data = await api.listDocuments(session.token);
      setDocumentsData(data);
    } catch (err: any) {
      console.error("Failed to load documents:", err);
    } finally {
      setLoadingDocs(false);
    }
  };

  useEffect(() => {
    if (isOpen && activeTab === "manage" && session?.token) {
      fetchDocuments();
    }
  }, [isOpen, activeTab, session]);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
      setUploadResult(null);
      setErrorMessage(null);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setSelectedFile(e.dataTransfer.files[0]);
      setUploadResult(null);
      setErrorMessage(null);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setErrorMessage("Please select a file to upload.");
      return;
    }

    if (!session?.token) {
      setErrorMessage("You must be signed in to upload documents.");
      return;
    }

    setUploading(true);
    setErrorMessage(null);
    setUploadResult(null);

    try {
      const res = await api.uploadDocument(
        selectedFile,
        selectedTargetRole,
        autoIndex,
        session.token
      );
      setUploadResult(res);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (err: any) {
      setErrorMessage(err.message || "Failed to upload document");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (role: string, filename: string) => {
    if (!confirm(`Are you sure you want to delete '${filename}' from ${role}?`)) {
      return;
    }

    setDeletingFile(`${role}/${filename}`);
    try {
      await api.deleteDocument(role, filename, session?.token);
      await fetchDocuments();
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (err: any) {
      alert(`Deletion failed: ${err.message}`);
    } finally {
      setDeletingFile(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-slate-900/60 backdrop-blur-md transition-opacity animate-fade-in"
        onClick={onClose}
      />

      {/* Modal Dialog */}
      <div className="relative w-full max-w-2xl overflow-hidden rounded-3xl border border-slate-200/80 bg-white/95 p-6 shadow-2xl backdrop-blur-2xl transition-all dark:border-slate-800/80 dark:bg-slate-900/95 max-h-[90vh] flex flex-col z-10 animate-fade-in">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-200/80 dark:border-slate-800/80">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-500 shadow-md shadow-emerald-500/20 text-white">
              <UploadCloud className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                Knowledge Base & Document Upload
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Upload departmental records (.md, .txt, .csv) with RBAC scope validation
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-xl p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Tab Switcher */}
        <div className="mt-4 flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800/70">
          <button
            onClick={() => setActiveTab("upload")}
            className={`flex-1 flex items-center justify-center gap-2 rounded-lg py-2 text-xs font-semibold transition-all ${
              activeTab === "upload"
                ? "bg-white text-emerald-600 shadow-sm dark:bg-slate-900 dark:text-emerald-400"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            }`}
          >
            <UploadCloud className="h-3.5 w-3.5" />
            Upload New Document
          </button>
          <button
            onClick={() => setActiveTab("manage")}
            className={`flex-1 flex items-center justify-center gap-2 rounded-lg py-2 text-xs font-semibold transition-all ${
              activeTab === "manage"
                ? "bg-white text-emerald-600 shadow-sm dark:bg-slate-900 dark:text-emerald-400"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            }`}
          >
            <FolderOpen className="h-3.5 w-3.5" />
            Manage Uploaded Documents
          </button>
        </div>

        {/* Content Body */}
        <div className="mt-4 flex-1 overflow-y-auto space-y-4 pr-1">
          {/* TAB 1: UPLOAD */}
          {activeTab === "upload" && (
            <div className="space-y-4">
              {/* Auth Warning if not logged in */}
              {!session ? (
                <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4 dark:border-amber-900/50 dark:bg-amber-950/30">
                  <div className="flex items-start gap-3">
                    <Lock className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-xs font-bold text-amber-900 dark:text-amber-200">
                        Sign In Required for Upload
                      </h4>
                      <p className="mt-1 text-[11px] text-amber-700 dark:text-amber-300">
                        Document uploads require role authentication to enforce enterprise access boundaries. Please sign in with a demo or custom account.
                      </p>
                      <button
                        onClick={onOpenAuth}
                        className="mt-2.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 shadow-sm transition-all"
                      >
                        Sign In with Demo Account
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3 flex items-center justify-between text-xs dark:bg-slate-800/40 dark:border-slate-800/80">
                  <div className="flex items-center gap-2">
                    <Shield className="h-4 w-4 text-purple-500" />
                    <span className="text-slate-600 dark:text-slate-400">Authenticated as:</span>
                    <span className="font-mono font-bold text-slate-800 dark:text-slate-200">
                      {session.username}
                    </span>
                  </div>
                  <span className="rounded-md bg-purple-100 px-2 py-0.5 text-[10px] font-bold text-purple-700 dark:bg-purple-950/60 dark:text-purple-300 uppercase">
                    Role: {session.role}
                  </span>
                </div>
              )}

              {/* Target Department Selection */}
              <div>
                <label className="block text-xs font-bold text-slate-800 dark:text-slate-200 mb-1.5">
                  Target Department Role:
                </label>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {DEPARTMENT_ROLES.map((d) => {
                    const isAllowed = allowedRoles.includes(d.id);
                    const isSelected = selectedTargetRole === d.id;

                    return (
                      <button
                        key={d.id}
                        type="button"
                        disabled={!isAllowed || !session}
                        onClick={() => setSelectedTargetRole(d.id)}
                        className={`flex items-center gap-2 rounded-xl border p-2.5 text-left text-xs transition-all ${
                          isSelected
                            ? "border-emerald-500 bg-emerald-50/80 text-emerald-800 font-semibold shadow-sm dark:bg-emerald-950/40 dark:text-emerald-300"
                            : isAllowed
                            ? "border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300"
                            : "border-slate-200/50 bg-slate-100/50 text-slate-400 dark:border-slate-800/40 dark:bg-slate-950/40 cursor-not-allowed opacity-60"
                        }`}
                      >
                        <span className="text-base">{d.icon}</span>
                        <div>
                          <div className="font-semibold text-[11px] leading-tight">{d.label}</div>
                          <span className="text-[9px] text-slate-400">
                            {isAllowed ? "Permitted" : "Restricted"}
                          </span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* File Dropzone */}
              <div>
                <label className="block text-xs font-bold text-slate-800 dark:text-slate-200 mb-1.5">
                  Select Document:
                </label>
                <div
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={handleDrop}
                  onClick={() => fileInputRef.current?.click()}
                  className={`border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition-all ${
                    selectedFile
                      ? "border-emerald-400 bg-emerald-50/40 dark:bg-emerald-950/20"
                      : "border-slate-300 hover:border-emerald-400 bg-slate-50/50 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800/30 dark:hover:bg-slate-800/50"
                  }`}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".md,.markdown,.txt,.csv"
                    className="hidden"
                    onChange={handleFileChange}
                  />

                  {selectedFile ? (
                    <div className="flex flex-col items-center gap-2">
                      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-400 shadow-md">
                        <FileCheck2 className="h-6 w-6" />
                      </div>
                      <div className="text-xs font-bold text-slate-800 dark:text-slate-200">
                        {selectedFile.name}
                      </div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400">
                        {(selectedFile.size / 1024).toFixed(1)} KB • {selectedFile.type || "text/plain"}
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedFile(null);
                          if (fileInputRef.current) fileInputRef.current.value = "";
                        }}
                        className="mt-1 text-[11px] text-red-500 hover:underline font-semibold"
                      >
                        Change File
                      </button>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center gap-2">
                      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-100 text-slate-400 dark:bg-slate-800 dark:text-slate-500">
                        <UploadCloud className="h-6 w-6" />
                      </div>
                      <div className="text-xs font-bold text-slate-700 dark:text-slate-300">
                        Click or drag & drop file to upload
                      </div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400">
                        Supported formats: Markdown (<code className="text-emerald-600 font-mono">.md</code>), Plain Text (<code className="text-emerald-600 font-mono">.txt</code>), or CSV (<code className="text-emerald-600 font-mono">.csv</code>)
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {/* Auto-Index Option */}
              <div className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-800/40">
                <div className="flex items-center gap-2">
                  <Layers className="h-4 w-4 text-cyan-500" />
                  <div>
                    <div className="text-xs font-bold text-slate-800 dark:text-slate-200">
                      Auto-Index into Vector Store
                    </div>
                    <div className="text-[10px] text-slate-500 dark:text-slate-400">
                      Instantly chunk and embed document so it is immediately searchable in RAG
                    </div>
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={autoIndex}
                  onChange={(e) => setAutoIndex(e.target.checked)}
                  className="h-4 w-4 rounded text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                />
              </div>

              {/* Error Message */}
              {errorMessage && (
                <div className="flex items-center gap-2 rounded-xl bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-300 border border-red-200 dark:border-red-900/40">
                  <AlertCircle className="h-4 w-4 shrink-0 text-red-500" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {/* Success Result Banner */}
              {uploadResult && (
                <div className="rounded-2xl border border-emerald-200 bg-emerald-50/80 p-4 dark:border-emerald-900/50 dark:bg-emerald-950/40 space-y-2 animate-fade-in">
                  <div className="flex items-center gap-2 text-emerald-800 dark:text-emerald-300 font-bold text-xs">
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                    <span>Upload & Vector Indexing Succeeded!</span>
                  </div>
                  <p className="text-[11px] text-emerald-700 dark:text-emerald-400">
                    {uploadResult.message}
                  </p>
                  <div className="flex flex-wrap gap-2 text-[10px]">
                    <span className="rounded-md bg-white/80 px-2 py-0.5 font-mono text-emerald-800 dark:bg-slate-900 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                      File: {uploadResult.filename}
                    </span>
                    <span className="rounded-md bg-white/80 px-2 py-0.5 font-mono text-emerald-800 dark:bg-slate-900 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                      Department: {uploadResult.role}
                    </span>
                    <span className="rounded-md bg-white/80 px-2 py-0.5 font-mono text-emerald-800 dark:bg-slate-900 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                      Chunks: {uploadResult.chunks_indexed}
                    </span>
                  </div>
                </div>
              )}

              {/* Upload Button */}
              <button
                type="button"
                disabled={!selectedFile || !session || uploading}
                onClick={handleUpload}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 py-3 text-xs font-bold text-white shadow-lg shadow-emerald-500/20 hover:from-emerald-700 hover:to-teal-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {uploading ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin" />
                    <span>Processing & Indexing Document...</span>
                  </>
                ) : (
                  <>
                    <UploadCloud className="h-4 w-4" />
                    <span>Upload to {selectedTargetRole.toUpperCase()} Knowledge Base</span>
                  </>
                )}
              </button>
            </div>
          )}

          {/* TAB 2: MANAGE DOCUMENTS */}
          {activeTab === "manage" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
                  Department Knowledge Base Files
                </span>
                <button
                  onClick={fetchDocuments}
                  disabled={loadingDocs}
                  className="flex items-center gap-1 text-[11px] text-indigo-600 dark:text-indigo-400 hover:underline font-semibold"
                >
                  <RefreshCw className={`h-3 w-3 ${loadingDocs ? "animate-spin" : ""}`} />
                  <span>Refresh</span>
                </button>
              </div>

              {!session ? (
                <div className="text-center py-8 text-slate-500 dark:text-slate-400 text-xs">
                  Please sign in to view documents for your authorized department role.
                </div>
              ) : loadingDocs ? (
                <div className="flex items-center justify-center py-10 gap-2 text-xs text-slate-500">
                  <RefreshCw className="h-4 w-4 animate-spin text-emerald-500" />
                  <span>Loading department records...</span>
                </div>
              ) : documentsData.length === 0 ? (
                <div className="text-center py-8 text-slate-500 text-xs">
                  No documents found for your accessible roles.
                </div>
              ) : (
                <div className="space-y-4">
                  {documentsData.map((summary) => (
                    <div
                      key={summary.role}
                      className="rounded-2xl border border-slate-200/80 bg-slate-50/60 p-4 dark:border-slate-800/80 dark:bg-slate-800/40"
                    >
                      <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-200/60 dark:border-slate-700/60">
                        <span className="text-xs font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
                          <span>{DEPARTMENT_ROLES.find((d) => d.id === summary.role)?.icon || "📁"}</span>
                          <span>{summary.role}</span>
                          <span className="text-[10px] font-normal text-slate-500">
                            ({summary.documents_count} files • {(summary.total_size_bytes / 1024).toFixed(1)} KB)
                          </span>
                        </span>
                      </div>

                      {summary.documents.length === 0 ? (
                        <p className="text-[11px] text-slate-400 italic py-2">
                          No files uploaded for this department yet.
                        </p>
                      ) : (
                        <div className="space-y-2">
                          {summary.documents.map((doc: DocumentItem) => {
                            const isDeleting = deletingFile === `${doc.role}/${doc.filename}`;

                            return (
                              <div
                                key={doc.filename}
                                className="flex items-center justify-between rounded-xl bg-white p-3 shadow-sm border border-slate-200/60 dark:bg-slate-900/60 dark:border-slate-800"
                              >
                                <div className="flex items-center gap-2.5 overflow-hidden pr-2">
                                  <FileText className="h-4 w-4 text-emerald-500 shrink-0" />
                                  <div className="truncate">
                                    <div className="text-xs font-bold text-slate-800 dark:text-slate-200 truncate">
                                      {doc.filename}
                                    </div>
                                    <div className="text-[10px] text-slate-400 flex items-center gap-2 mt-0.5">
                                      <span>{(doc.file_size_bytes / 1024).toFixed(1)} KB</span>
                                      <span>•</span>
                                      <span>{new Date(doc.last_modified).toLocaleDateString()}</span>
                                    </div>
                                  </div>
                                </div>

                                <button
                                  type="button"
                                  disabled={isDeleting}
                                  onClick={() => handleDelete(doc.role, doc.filename)}
                                  title="Delete document and re-index"
                                  className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-950/40 dark:hover:text-red-400 transition-all shrink-0"
                                >
                                  {isDeleting ? (
                                    <RefreshCw className="h-4 w-4 animate-spin text-red-500" />
                                  ) : (
                                    <Trash2 className="h-4 w-4" />
                                  )}
                                </button>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
