import os
import json
import threading
from uuid import uuid4
from datetime import datetime
from typing import Dict, Optional, List, Any

from app.core.config import settings
from app.core.security import get_password_hash
from app.core.postgres import get_db_cursor, get_dict_cursor


# ==============================================================================
# 1. PostgreSQL User Database (Primary)
# ==============================================================================

class PostgresUserDatabase:
    """
    PostgreSQL-backed user repository for authentication and RBAC.
    Automatically initializes table schema and seeds default demo accounts.
    """

    def __init__(self):
        self._init_db()

    def _init_db(self):
        """Creates the users table and seeds initial accounts if empty."""
        try:
            with get_db_cursor() as cur:
                cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id VARCHAR(64) PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    role VARCHAR(50) NOT NULL,
                    logged_in BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);")

                # Check if users already seeded
                cur.execute("SELECT COUNT(*) FROM users;")
                count = cur.fetchone()[0]
                if count == 0:
                    self._seed_default_users(cur)
        except Exception as e:
            print(f"⚠️ PostgresUserDatabase initialization notice: {e}")

    def _seed_default_users(self, cur):
        """Seeds standard demo accounts into PostgreSQL."""
        default_pwd = get_password_hash("password123")
        users = [
            ("admin", default_pwd, "c-suite"),
            ("finance_user", default_pwd, "finance"),
            ("hr_user", default_pwd, "hr"),
            ("eng_user", default_pwd, "engineering"),
            ("mkt_user", default_pwd, "marketing"),
            ("emp_user", default_pwd, "employee"),
        ]
        for username, hashed_pwd, role in users:
            uid = str(uuid4())
            cur.execute("""
            INSERT INTO users (id, username, password, role, logged_in)
            VALUES (%s, %s, %s, %s, FALSE)
            ON CONFLICT (username) DO NOTHING;
            """, (uid, username, hashed_pwd, role))

    def _format_user(self, row: Dict[str, Any]) -> Dict[str, Any]:
        item = dict(row)
        if isinstance(item.get("created_at"), datetime):
            item["created_at"] = item["created_at"].isoformat()
        return item

    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Retrieves user by username from PostgreSQL."""
        try:
            with get_dict_cursor() as cur:
                cur.execute("SELECT * FROM users WHERE username = %s LIMIT 1;", (username,))
                row = cur.fetchone()
                if row:
                    return self._format_user(row)
        except Exception as e:
            print(f"Postgres get_by_username error: {e}")
        return None

    def get_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves user by ID from PostgreSQL."""
        try:
            with get_dict_cursor() as cur:
                cur.execute("SELECT * FROM users WHERE id = %s LIMIT 1;", (user_id,))
                row = cur.fetchone()
                if row:
                    return self._format_user(row)
        except Exception as e:
            print(f"Postgres get_by_id error: {e}")
        return None

    def create(self, username: str, password_hash: str, role: str) -> Dict[str, Any]:
        """Creates a new user record in PostgreSQL."""
        uid = str(uuid4())
        now = datetime.utcnow()
        try:
            with get_db_cursor() as cur:
                cur.execute("""
                INSERT INTO users (id, username, password, role, logged_in, created_at)
                VALUES (%s, %s, %s, %s, FALSE, %s);
                """, (uid, username, password_hash, role, now))
            return {
                "id": uid,
                "username": username,
                "password": password_hash,
                "role": role,
                "logged_in": False,
                "created_at": now.isoformat()
            }
        except Exception as e:
            if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
                raise ValueError(f"Username '{username}' already exists.")
            raise e

    def set_login_status(self, username: str, logged_in: bool) -> bool:
        """Updates login status in PostgreSQL."""
        try:
            with get_db_cursor() as cur:
                cur.execute("UPDATE users SET logged_in = %s WHERE username = %s;", (logged_in, username))
                return cur.rowcount > 0
        except Exception:
            return False

    def list_all(self) -> List[Dict[str, Any]]:
        """Lists all users without password hashes."""
        try:
            with get_dict_cursor() as cur:
                cur.execute("SELECT id, username, role, logged_in, created_at FROM users ORDER BY created_at ASC;")
                rows = cur.fetchall()
                result = []
                for r in rows:
                    item = dict(r)
                    if isinstance(item.get("created_at"), datetime):
                        item["created_at"] = item["created_at"].isoformat()
                    result.append(item)
                return result
        except Exception:
            return []


# ==============================================================================
# 2. JSON File User Database (Secondary Fallback)
# ==============================================================================

class JsonUserDatabase:
    """
    Thread-safe JSON file-backed database for user management (`data/users.json`).
    """

    def __init__(self, db_path: str = settings.DB_FILE):
        self.db_path = db_path
        self._lock = threading.RLock()
        self._ensure_db_exists()

    def _ensure_db_exists(self) -> None:
        with self._lock:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            if not os.path.exists(self.db_path):
                demo_users = self._generate_default_users()
                with open(self.db_path, "w", encoding="utf-8") as f:
                    json.dump(demo_users, f, indent=4)

    def _generate_default_users(self) -> Dict[str, Dict[str, Any]]:
        default_pwd = get_password_hash("password123")
        now = datetime.utcnow().isoformat()
        users = [
            ("admin", default_pwd, "c-suite"),
            ("finance_user", default_pwd, "finance"),
            ("hr_user", default_pwd, "hr"),
            ("eng_user", default_pwd, "engineering"),
            ("mkt_user", default_pwd, "marketing"),
            ("emp_user", default_pwd, "employee"),
        ]
        db = {}
        for username, hashed_pwd, role in users:
            uid = str(uuid4())
            db[uid] = {
                "id": uid,
                "username": username,
                "password": hashed_pwd,
                "role": role,
                "logged_in": False,
                "created_at": now
            }
        return db

    def _read_db(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            if not os.path.exists(self.db_path):
                return {}
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}

    def _write_db(self, data: Dict[str, Dict[str, Any]]) -> None:
        with self._lock:
            temp_path = f"{self.db_path}.tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
            os.replace(temp_path, self.db_path)

    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        users = self._read_db()
        for uid, user in users.items():
            if user.get("username") == username:
                user_copy = user.copy()
                user_copy.setdefault("id", uid)
                return user_copy
        return None

    def get_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        users = self._read_db()
        user = users.get(user_id)
        if user:
            user_copy = user.copy()
            user_copy.setdefault("id", user_id)
            return user_copy
        return None

    def create(self, username: str, password_hash: str, role: str) -> Dict[str, Any]:
        with self._lock:
            users = self._read_db()
            for u in users.values():
                if u.get("username") == username:
                    raise ValueError(f"Username '{username}' already exists.")
            user_id = str(uuid4())
            new_user = {
                "id": user_id,
                "username": username,
                "password": password_hash,
                "role": role,
                "logged_in": False,
                "created_at": datetime.utcnow().isoformat()
            }
            users[user_id] = new_user
            self._write_db(users)
            return new_user

    def set_login_status(self, username: str, logged_in: bool) -> bool:
        with self._lock:
            users = self._read_db()
            for uid, user in users.items():
                if user.get("username") == username:
                    user["logged_in"] = logged_in
                    self._write_db(users)
                    return True
            return False

    def list_all(self) -> List[Dict[str, Any]]:
        users = self._read_db()
        result = []
        for uid, user in users.items():
            result.append({
                "id": user.get("id", uid),
                "username": user.get("username"),
                "role": user.get("role"),
                "logged_in": user.get("logged_in", False),
                "created_at": user.get("created_at")
            })
        return result


# ==============================================================================
# 3. Master User Repository (Selectable via USER_DB_TYPE in .env)
# ==============================================================================

class MasterUserDatabase:
    """
    Unified User Repository that dynamically selects PostgreSQL or JSON storage
    as configured by USER_DB_TYPE in .env.
    """

    def __init__(self):
        self.json_db = JsonUserDatabase()
        self.postgres_db = None
        self._init_postgres()

    def _init_postgres(self):
        try:
            from app.core.postgres import is_postgres_connected
            if is_postgres_connected():
                self.postgres_db = PostgresUserDatabase()
            else:
                self.postgres_db = None
        except Exception as e:
            print(f"⚠️ Postgres init skipped: {e}")
            self.postgres_db = None

    @property
    def active_store(self):
        configured = os.getenv("USER_DB_TYPE", settings.USER_DB_TYPE).lower().strip()
        if configured == "postgres" and self.postgres_db is not None:
            return self.postgres_db
        return self.json_db

    @property
    def db_type(self) -> str:
        return "postgres" if self.active_store == self.postgres_db else "json"

    @property
    def active_db_type(self) -> str:
        return self.db_type

    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        try:
            res = self.active_store.get_by_username(username)
            if res:
                return res
        except Exception:
            pass
        return self.json_db.get_by_username(username)

    def get_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            res = self.active_store.get_by_id(user_id)
            if res:
                return res
        except Exception:
            pass
        return self.json_db.get_by_id(user_id)

    def create(self, username: str, password_hash: str, role: str) -> Dict[str, Any]:
        user = None
        try:
            if self.active_store != self.json_db:
                user = self.active_store.create(username, password_hash, role)
        except Exception as e:
            if "already exists" in str(e).lower():
                raise e
            user = None

        if not user:
            user = self.json_db.create(username, password_hash, role)
        else:
            try:
                self.json_db.create(username, password_hash, role)
            except Exception:
                pass
        return user

    def set_login_status(self, username: str, logged_in: bool) -> bool:
        try:
            self.active_store.set_login_status(username, logged_in)
        except Exception:
            pass
        try:
            self.json_db.set_login_status(username, logged_in)
        except Exception:
            pass
        return True

    def list_all(self) -> List[Dict[str, Any]]:
        try:
            users = self.active_store.list_all()
            if users:
                return users
        except Exception:
            pass
        return self.json_db.list_all()


user_db = MasterUserDatabase()
