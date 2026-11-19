import os
import sys

# Prevent watchfiles inotify instance exhaustion on Linux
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

# Ensure adk-backend directory is on sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app.main import app

if __name__ == "__main__":
    import uvicorn
    from app.core.config import settings

    app_dir = os.path.join(CURRENT_DIR, "app")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        reload_dirs=[app_dir],
        reload_excludes=["venv", ".venv", "chroma_db", "faiss_vectors", "data", "*.sqlite3*", "*.npz", "*.json"]
    )
