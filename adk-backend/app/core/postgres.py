import os
from contextlib import contextmanager
from typing import Optional, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor

from app.core.config import settings


def get_postgres_connection():
    """
    Connects to the system/local machine PostgreSQL instance using
    configured credentials (DATABASE_URL or host/port/user/password/db).
    """
    # 1. Try explicit DATABASE_URL if configured
    if settings.DATABASE_URL:
        try:
            return psycopg2.connect(settings.DATABASE_URL)
        except Exception:
            pass

    # 2. Try TCP connection to host/port (standard local machine PostgreSQL)
    try:
        return psycopg2.connect(
            dbname=settings.POSTGRES_DB,
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            host=settings.POSTGRES_HOST,
            port=settings.POSTGRES_PORT,
            connect_timeout=5
        )
    except Exception as tcp_err:
        # 3. Fallback: Try local Unix domain socket if on Linux/Unix
        for sock_dir in ["/var/run/postgresql", "/run/postgresql", "/tmp"]:
            if os.path.exists(sock_dir):
                try:
                    return psycopg2.connect(
                        dbname=settings.POSTGRES_DB,
                        user=settings.POSTGRES_USER,
                        password=settings.POSTGRES_PASSWORD,
                        host=sock_dir,
                        port=settings.POSTGRES_PORT,
                        connect_timeout=3
                    )
                except Exception:
                    pass

        raise ConnectionError(
            f"Could not connect to local machine PostgreSQL at {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT} "
            f"as user '{settings.POSTGRES_USER}' on database '{settings.POSTGRES_DB}'. Error: {tcp_err}"
        )


def is_postgres_connected() -> bool:
    """Checks whether the local machine PostgreSQL is reachable."""
    try:
        conn = get_postgres_connection()
        conn.close()
        return True
    except Exception:
        return False


@contextmanager
def get_db_cursor(commit: bool = True):
    """Context manager yielding a database cursor and handling commit/rollback/close."""
    conn = get_postgres_connection()
    try:
        with conn.cursor() as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def get_dict_cursor(commit: bool = True):
    """Context manager yielding a RealDictCursor (returns rows as dicts)."""
    conn = get_postgres_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
