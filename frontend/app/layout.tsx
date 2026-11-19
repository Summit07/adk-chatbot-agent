import type { Metadata } from "next";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChatBot – Role-Based Enterprise AI Assistant",
  description: "Secure, Role-Gated Enterprise RAG Chatbot powered by FastAPI, ChromaDB, FAISS, and Groq LLaMA-3.",
  icons: {
    icon: "/favicon.ico",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="antialiased selection:bg-indigo-500 selection:text-white">
        <Providers>
          <div className="relative min-h-screen overflow-hidden bg-slate-50 dark:bg-slate-950">
            {/* Ambient Background Gradient Mesh */}
            <div className="pointer-events-none fixed inset-0 z-0 bg-mesh-gradient dark:bg-mesh-dark opacity-70" />
            
            {/* Glow Orbs */}
            <div className="pointer-events-none fixed -top-40 -left-40 h-96 w-96 rounded-full bg-indigo-500/10 dark:bg-indigo-500/15 blur-3xl" />
            <div className="pointer-events-none fixed -bottom-40 -right-40 h-96 w-96 rounded-full bg-cyan-500/10 dark:bg-cyan-500/15 blur-3xl" />

            <div className="relative z-10 flex min-h-screen flex-col">
              {children}
            </div>
          </div>
        </Providers>
      </body>
    </html>
  );
}
