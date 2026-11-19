#!/usr/bin/env python3
"""
Convenience entry point for running the Google ADK FastAPI backend server.
Run with: python run.py
"""
import os
import sys

# Prevent watchfiles "Too many open files (os error 24)" on Linux systems
os.environ.setdefault("WATCHFILES_FORCE_POLLING", "true")

try:
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft < 65536 and hard >= 65536:
        resource.setrlimit(resource.RLIMIT_NOFILE, (65536, hard))
    elif soft < hard:
        resource.setrlimit(resource.RLIMIT_NOFILE, (hard, hard))
except Exception:
    pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import uvicorn
from app.core.config import settings

if __name__ == "__main__":
    app_dir = os.path.join(CURRENT_DIR, "app")
    print(f"🚀 Starting ITcellBot Google ADK Backend on http://{settings.HOST}:{settings.PORT}")
    print(f"🤖 Powered by Google Agent Development Kit (ADK) & Gemini")
    print(f"📁 Watching application changes in: {app_dir}")
    print(f"📖 Swagger UI Documentation: http://localhost:{settings.PORT}/docs")
    print(f"📖 ReDoc Documentation: http://localhost:{settings.PORT}/redoc")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        reload_dirs=[app_dir],
        reload_excludes=[
            "venv",
            ".venv",
            "chroma_db",
            "faiss_vectors",
            "data",
            "*.sqlite3*",
            "*.npz",
            "*.json"
        ]
    )
