# 🌐 ChatBot Next.js 16 Frontend

A modern, responsive, enterprise-grade **Next.js 16** frontend built with **Tailwind CSS**, **next-themes** (Dark & Night mode), and radiant color gradients for interacting with the **ChatBot FastAPI** backend.

---

## ✨ Features

- ⚡ **Next.js 16 (App Router + Turbopack)**: Blazing fast performance and production optimization.
- 🎨 **Modern Design & Color Gradients**: Ambient mesh background, glassmorphism (`backdrop-blur-xl`), subtle gradient borders, and responsive layouts.
- 🌓 **Dark & Night Mode (`next-themes`)**: Smooth theme transition supporting Dark, Light, and System modes with a dedicated toggle.
- 💬 **Interactive ChatBot Assistant**:
  - Role-gated conversational UI grounded in department documentation.
  - Multi-turn conversation memory with instant clear option.
  - Retrieved context citations showing filename, score, and expandable excerpts.
  - Role-based preset prompt chips (Finance, HR, Engineering, Marketing, C-Suite, Employee).
- 🔐 **Authentication & RBAC**:
  - Sign In & Register modal with JWT bearer token management.
  - Quick **One-Click Demo Login** buttons for all department test accounts (`admin`, `finance_user`, `hr_user`, `eng_user`, `mkt_user`, `emp_user`).
  - Active session indicator and role permissions scope viewer.
- 🗄️ **Dual Vector Database Switcher**:
  - Real-time switching between **ChromaDB (Primary)** and **FAISS (Secondary)**.
  - Real-time collection and chunk count breakdown per department.
  - One-click knowledge base re-indexing trigger (`POST /build_vectors`).
- 🏥 **Live Backend Health Indicator**:
  - Automatic heartbeat ping to FastAPI backend (`http://localhost:8000/health`).

---

## 🚀 Getting Started

### 1. Ensure Backend is Running

Start the FastAPI backend server first (runs on port 8000):

```bash
cd backend
python run.py
```

### 2. Launch the Next.js Frontend

From the `frontend` folder:

```bash
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 🛠️ Environment Configuration

By default, the frontend connects to `http://localhost:8000`. To customize the backend URL, create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 📦 Tech Stack

- **Framework**: Next.js 16.1.6
- **UI Library**: React 19
- **Styling**: Tailwind CSS 3.4 with custom gradients and dark mode
- **Theme**: `next-themes` (Dark/Light/System)
- **Icons**: `lucide-react`
