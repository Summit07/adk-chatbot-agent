"use client";

import { useState, useRef, useEffect } from "react";
import {
  Send,
  Bot,
  User,
  Sparkles,
  ShieldAlert,
  FileText,
  Trash2,
  ChevronDown,
  ChevronUp,
  Clock,
  Layers,
  ArrowRight,
} from "lucide-react";
import { api, ChatResponse, DocumentSource, UserSession } from "@/lib/api";

interface ChatMessage {
  id: string;
  sender: "user" | "bot";
  text: string;
  role: string;
  sources?: DocumentSource[];
  latency?: number;
  isDenied?: boolean;
}

interface ChatInterfaceProps {
  selectedRole: string;
  session: UserSession | null;
  onOpenRoleModal: () => void;
}

const ROLE_SUGGESTIONS: Record<string, string[]> = {
  finance: [
    "What was our quarterly revenue performance reported?",
    "Summarize the key financial highlights and EBITDA margins.",
    "List operational and vendor service expenses.",
  ],
  hr: [
    "Who has the highest leave balance left this year?",
    "Show employee attendance percentage and performance ratings.",
    "What is the standard leave and holiday policy?",
  ],
  engineering: [
    "Explain our current CI/CD pipeline and deployment architecture.",
    "What are the core microservices in the technology stack?",
    "Summarize the security and infrastructure guidelines.",
  ],
  marketing: [
    "What were our primary marketing campaign metrics in Q4 2024?",
    "Compare Q1 vs Q2 lead generation and conversion numbers.",
    "What are the target customer segments for our products?",
  ],
  "c-suite": [
    "Provide an executive overview of finance, HR, and engineering.",
    "What are the primary operational risks and revenue drivers?",
    "Summarize cross-departmental headcount and performance.",
  ],
  employee: [
    "Where can I check the company leave policy?",
    "What are standard office hours and attendance requirements?",
    "What statutory employee benefits are provided?",
  ],
};

export function ChatInterface({
  selectedRole,
  session,
  onOpenRoleModal,
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "bot",
      text: `Hello! I am **ChatBot**, your role-aware enterprise assistant. You are currently querying with **${selectedRole}** access. How can I assist you with your department records today?`,
      role: selectedRole,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (queryText?: string) => {
    const textToSend = (queryText || input).trim();
    if (!textToSend || loading) return;

    const userMessage: ChatMessage = {
      id: `user_${Date.now()}`,
      sender: "user",
      text: textToSend,
      role: selectedRole,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const res = await api.sendChat(
        textToSend,
        selectedRole,
        session?.token || null
      );

      const isDenied =
        res.response.toLowerCase().includes("access denied") ||
        res.response.toLowerCase().includes("not authorized");

      const botMessage: ChatMessage = {
        id: `bot_${Date.now()}`,
        sender: "bot",
        text: res.response,
        role: res.role,
        sources: res.sources,
        latency: res.latency_ms,
        isDenied,
      };

      setMessages((prev) => [...prev, botMessage]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `bot_err_${Date.now()}`,
          sender: "bot",
          text: `⚠️ **Error communicating with ChatBot**: ${err.message || "Failed to fetch response"}`,
          role: selectedRole,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = async () => {
    try {
      await api.clearHistory(selectedRole, session?.username);
    } catch {}
    setMessages([
      {
        id: `welcome_${Date.now()}`,
        sender: "bot",
        text: `Memory cleared. You are querying as **${selectedRole}**. How can I assist you?`,
        role: selectedRole,
      },
    ]);
  };

  const toggleSources = (msgId: string) => {
    setExpandedSources((prev) => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  const suggestions = ROLE_SUGGESTIONS[selectedRole] || ROLE_SUGGESTIONS["finance"];

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white/70 shadow-xl backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-900/60">
      {/* Chat Header */}
      <div className="flex items-center justify-between border-b border-slate-200/80 px-4 py-3 dark:border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="relative flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 p-0.5 shadow-sm">
            <div className="flex h-full w-full items-center justify-center rounded-[10px] bg-white dark:bg-slate-950">
              <Bot className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-bold text-slate-900 dark:text-white">
                ChatBot Conversation
              </span>
              <span className="rounded-md border border-indigo-500/30 bg-indigo-50 px-1.5 py-0.2 text-[10px] font-semibold text-indigo-600 dark:bg-indigo-950/40 dark:text-indigo-400 capitalize">
                {selectedRole} Scope
              </span>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400">
              Retrieval strictly grounded in {selectedRole} documentation
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={onOpenRoleModal}
            className="flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-medium text-slate-500 hover:bg-slate-100 hover:text-indigo-600 dark:text-slate-400 dark:hover:bg-slate-800"
          >
            <ShieldAlert className="h-3.5 w-3.5" />
            <span>Scope Info</span>
          </button>
          <button
            onClick={handleClearChat}
            title="Clear Chat History"
            className="flex items-center gap-1 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-red-500 dark:hover:bg-slate-800"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start gap-3 ${
              msg.sender === "user" ? "flex-row-reverse" : "flex-row"
            } animate-slide-up`}
          >
            {/* Avatar */}
            <div
              className={`flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-xl shadow-sm ${
                msg.sender === "user"
                  ? "bg-gradient-to-tr from-indigo-600 to-purple-600 text-white"
                  : msg.isDenied
                  ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30"
                  : "bg-white text-indigo-600 dark:bg-slate-800 dark:text-indigo-400 border border-slate-200 dark:border-slate-700"
              }`}
            >
              {msg.sender === "user" ? (
                <User className="h-4 w-4" />
              ) : msg.isDenied ? (
                <ShieldAlert className="h-4 w-4" />
              ) : (
                <Bot className="h-4 w-4" />
              )}
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-xs leading-relaxed shadow-sm ${
                msg.sender === "user"
                  ? "bg-gradient-to-r from-indigo-600 to-indigo-700 text-white font-medium shadow-indigo-500/10"
                  : msg.isDenied
                  ? "border border-amber-500/30 bg-amber-50/80 text-amber-900 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-200"
                  : "border border-slate-200/90 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-800/80 dark:text-slate-100"
              }`}
            >
              {/* Formatted Text Content */}
              <div className="whitespace-pre-wrap break-words">
                {msg.text.split("\n").map((line, idx) => {
                  if (line.startsWith("### ")) {
                    return (
                      <h4 key={idx} className="font-bold text-sm my-1">
                        {line.replace("### ", "")}
                      </h4>
                    );
                  }
                  if (line.startsWith("- ") || line.startsWith("* ")) {
                    return (
                      <div key={idx} className="flex items-start gap-1.5 ml-1 my-0.5">
                        <span className="text-indigo-400">•</span>
                        <span>{line.substring(2)}</span>
                      </div>
                    );
                  }
                  return (
                    <p key={idx} className={idx > 0 ? "mt-1.5" : ""}>
                      {line}
                    </p>
                  );
                })}
              </div>

              {/* Citations / Sources Accordion */}
              {msg.sources && msg.sources.length > 0 && (
                <div className="mt-3 border-t border-slate-200/60 pt-2 dark:border-slate-700/60">
                  <button
                    onClick={() => toggleSources(msg.id)}
                    className="flex items-center gap-1.5 text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                  >
                    <FileText className="h-3 w-3" />
                    <span>
                      {msg.sources.length} Retrieved Context Sources
                    </span>
                    {expandedSources[msg.id] ? (
                      <ChevronUp className="h-3 w-3" />
                    ) : (
                      <ChevronDown className="h-3 w-3" />
                    )}
                  </button>

                  {expandedSources[msg.id] && (
                    <div className="mt-2 space-y-1.5 max-h-48 overflow-y-auto">
                      {msg.sources.map((src, i) => (
                        <div
                          key={i}
                          className="rounded-lg border border-slate-200/80 bg-slate-50 p-2 text-[10px] dark:border-slate-800 dark:bg-slate-900/80"
                        >
                          <div className="flex items-center justify-between font-semibold text-slate-700 dark:text-slate-300">
                            <span className="truncate max-w-[200px] flex items-center gap-1">
                              📄 {src.filename}
                            </span>
                            {src.similarity_score !== undefined && (
                              <span className="rounded bg-indigo-500/10 px-1 py-0.2 text-indigo-600 dark:text-indigo-400 font-mono">
                                sim: {(src.similarity_score * 100).toFixed(1)}%
                              </span>
                            )}
                          </div>
                          <p className="mt-1 line-clamp-2 text-slate-500 dark:text-slate-400 italic">
                            &ldquo;{src.snippet}&rdquo;
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Latency Footer */}
              {msg.latency && (
                <div className="mt-2 text-[10px] text-slate-400 flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  <span>{msg.latency} ms</span>
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Loading Bubble */}
        {loading && (
          <div className="flex items-start gap-3 animate-fade-in">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-white border border-slate-200 text-indigo-600 dark:bg-slate-800 dark:border-slate-700 dark:text-indigo-400">
              <Bot className="h-4 w-4" />
            </div>
            <div className="rounded-2xl border border-slate-200/80 bg-white px-4 py-3 shadow-sm dark:border-slate-800 dark:bg-slate-800/80">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
                <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce" />
                <span
                  className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce"
                  style={{ animationDelay: "0.2s" }}
                />
                <span
                  className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce"
                  style={{ animationDelay: "0.4s" }}
                />
                <span className="ml-1 text-[11px]">
                  Retrieving {selectedRole} context & generating reply...
                </span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggestion Chips */}
      <div className="border-t border-slate-200/60 bg-slate-50/50 px-4 py-2 dark:border-slate-800/60 dark:bg-slate-950/40">
        <div className="flex items-center gap-1 text-[10px] font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
          <Sparkles className="h-3 w-3 text-indigo-500" />
          Suggested queries for {selectedRole}
        </div>
        <div className="flex flex-wrap gap-1.5">
          {suggestions.map((s, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(s)}
              disabled={loading}
              className="flex items-center gap-1 rounded-lg border border-slate-200/90 bg-white/90 px-2.5 py-1 text-[11px] text-slate-700 shadow-sm hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 dark:hover:border-indigo-500/50 transition-all text-left truncate max-w-full"
            >
              <span className="truncate">{s}</span>
              <ArrowRight className="h-2.5 w-2.5 flex-shrink-0 text-slate-400" />
            </button>
          ))}
        </div>
      </div>

      {/* Input Box */}
      <div className="border-t border-slate-200/80 p-3 sm:p-4 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
            placeholder={`Ask ChatBot about ${selectedRole} data...`}
            className="flex-1 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs text-slate-900 placeholder-slate-400 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-800/90 dark:text-white"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-md hover:from-indigo-500 hover:to-purple-500 disabled:opacity-40 transition-all flex-shrink-0"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
