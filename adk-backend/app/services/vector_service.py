import os
import json
import sqlite3
import shutil
import time
from uuid import uuid4
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

from app.core.config import settings
from app.core.postgres import get_db_cursor, get_dict_cursor
from app.services.document_loader import DocumentLoader, TextSplitter, Document
from app.schemas.vector import RoleVectorStatus, BuildVectorsResponse, VectorStoreStatusResponse
from app.observability import trace_span, metrics, obs_logger


class EmbeddingManager:
    """Manages the SentenceTransformer embedding model."""

    _instance = None
    _model = None

    @classmethod
    def get_model(cls):
        if cls._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                try:
                    cls._model = SentenceTransformer(
                        settings.EMBEDDING_MODEL_NAME,
                        local_files_only=True
                    )
                except Exception:
                    cls._model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
            except Exception as e:
                print(f"⚠️ Warning: Could not initialize SentenceTransformer: {e}")
                cls._model = None
        return cls._model

    @classmethod
    def encode(cls, texts: List[str]) -> np.ndarray:
        """Encodes texts to normalized embeddings array of shape (N, D)."""
        if not texts:
            return np.empty((0, settings.EMBEDDING_DIMENSION), dtype=np.float32)

        model = cls.get_model()
        if model is not None:
            embs = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
            return np.array(embs, dtype=np.float32)
        else:
            rng = np.random.RandomState(42)
            raw = rng.randn(len(texts), settings.EMBEDDING_DIMENSION).astype(np.float32)
            norms = np.linalg.norm(raw, axis=1, keepdims=True) + 1e-10
            return raw / norms


# ==============================================================================
# 1. PostgreSQL pgvector Vector Store Implementation (Primary)
# ==============================================================================

class PGVectorStore:
    """
    PostgreSQL vector store adapter using pgvector.
    Persists document chunks and 384-dimensional dense vectors in table `document_chunks`.
    """

    def __init__(self):
        self.db_type = "postgres"
        self.persist_dir = "PostgreSQL (pgvector)"
        self._init_db()

    def _init_db(self):
        """Ensures pgvector extension and document_chunks table schema exist."""
        try:
            with get_db_cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute(f"""
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id VARCHAR(128) PRIMARY KEY,
                    role VARCHAR(50) NOT NULL,
                    content TEXT NOT NULL,
                    metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                    embedding vector({settings.EMBEDDING_DIMENSION}) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_doc_chunks_role ON document_chunks(role);")
                try:
                    cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_doc_chunks_embedding 
                    ON document_chunks USING hnsw (embedding vector_cosine_ops);
                    """)
                except Exception:
                    pass
        except Exception as e:
            print(f"⚠️ PGVectorStore initialization notice: {e}")

    def save_role_documents(self, role: str, documents: List[Document], embeddings: np.ndarray) -> None:
        role_clean = role.lower().strip()
        try:
            with get_db_cursor() as cur:
                for idx, (doc, emb) in enumerate(zip(documents, embeddings)):
                    chunk_id = f"{role_clean}_{idx}_{time.time()}_{uuid4().hex[:6]}"
                    meta_json = json.dumps(doc.metadata)
                    cur.execute("""
                    INSERT INTO document_chunks (id, role, content, metadata, embedding)
                    VALUES (%s, %s, %s, %s, %s::vector)
                    ON CONFLICT (id) DO UPDATE 
                    SET content = EXCLUDED.content, embedding = EXCLUDED.embedding, metadata = EXCLUDED.metadata;
                    """, (chunk_id, role_clean, doc.page_content, meta_json, emb.tolist()))
        except Exception as e:
            print(f"PGVectorStore save error: {e}")

    def search(self, role: str, query_emb: np.ndarray, top_k: int = 10) -> List[Tuple[Dict[str, Any], float]]:
        role_clean = role.lower().strip()
        try:
            with get_db_cursor() as cur:
                cur.execute("""
                SELECT content, metadata, 1.0 - (embedding <=> %s::vector) AS score
                FROM document_chunks
                WHERE role = %s
                ORDER BY embedding <=> %s::vector ASC
                LIMIT %s;
                """, (query_emb.tolist(), role_clean, query_emb.tolist(), top_k))
                rows = cur.fetchall()

                matches = []
                for content, meta, score in rows:
                    doc_dict = {
                        "page_content": content,
                        "metadata": meta if isinstance(meta, dict) else json.loads(meta or "{}")
                    }
                    matches.append((doc_dict, float(max(0.0, score))))
                return matches
        except Exception as e:
            print(f"PGVectorStore search error: {e}")
            return []

    def get_role_status(self, role: str) -> Tuple[int, int, List[str]]:
        role_clean = role.lower().strip()
        try:
            with get_db_cursor() as cur:
                cur.execute("""
                SELECT count(*), json_agg(DISTINCT metadata->>'source')
                FROM document_chunks
                WHERE role = %s;
                """, (role_clean,))
                row = cur.fetchone()
                if row:
                    count = row[0] or 0
                    sources_raw = row[1] or []
                    sources = [s for s in sources_raw if s]
                    return count, len(sources), sorted(sources)
        except Exception:
            pass
        return 0, 0, []

    def clear_role(self, role: str):
        role_clean = role.lower().strip()
        try:
            with get_db_cursor() as cur:
                cur.execute("DELETE FROM document_chunks WHERE role = %s;", (role_clean,))
        except Exception as e:
            print(f"PGVector clear_role error: {e}")

    def reset_storage(self):
        try:
            with get_db_cursor() as cur:
                cur.execute("TRUNCATE TABLE document_chunks;")
        except Exception as e:
            print(f"PGVector reset_storage error: {e}")


# ==============================================================================
# 2. ChromaDB Vector Store Implementation (Secondary)
# ==============================================================================

class PersistentChromaCollection:
    """
    Lightweight, persistent Chroma-compatible collection using SQLite.
    Emulates chromadb's Collection API if the official C/Rust chromadb package
    is not installed, while writing to the exact same chroma_db directory.
    """

    def __init__(self, name: str, db_path: str):
        self.name = name
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("""
            CREATE TABLE IF NOT EXISTS collections (
                name TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id TEXT PRIMARY KEY,
                collection_name TEXT,
                document TEXT,
                metadata TEXT,
                embedding BLOB,
                FOREIGN KEY(collection_name) REFERENCES collections(name)
            )
            """)
            cur.execute("INSERT OR IGNORE INTO collections (name) VALUES (?)", (self.name,))
            conn.commit()

    def count(self) -> int:
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM records WHERE collection_name = ?", (self.name,))
            row = cur.fetchone()
            return row[0] if row else 0

    def clear(self):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM records WHERE collection_name = ?", (self.name,))
            conn.commit()

    def add(self, ids: List[str], documents: List[str], embeddings: List[List[float]], metadatas: List[Dict[str, Any]]):
        with self._get_conn() as conn:
            cur = conn.cursor()
            for doc_id, doc, emb, meta in zip(ids, documents, embeddings, metadatas):
                emb_blob = np.array(emb, dtype=np.float32).tobytes()
                meta_json = json.dumps(meta)
                cur.execute("""
                INSERT OR REPLACE INTO records (id, collection_name, document, metadata, embedding)
                VALUES (?, ?, ?, ?, ?)
                """, (doc_id, self.name, doc, meta_json, emb_blob))
            conn.commit()

    def query(self, query_embeddings: List[List[float]], n_results: int = 10) -> Dict[str, Any]:
        q_emb = np.array(query_embeddings[0], dtype=np.float32)

        docs = []
        metas = []
        embs = []
        ids = []

        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, document, metadata, embedding FROM records WHERE collection_name = ?", (self.name,))
            rows = cur.fetchall()

        if not rows:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        for r_id, doc, meta_str, emb_blob in rows:
            ids.append(r_id)
            docs.append(doc)
            metas.append(json.loads(meta_str))
            embs.append(np.frombuffer(emb_blob, dtype=np.float32))

        doc_embs = np.array(embs, dtype=np.float32)

        # Cosine similarity
        dot = np.dot(doc_embs, q_emb)
        norm_d = np.linalg.norm(doc_embs, axis=1)
        norm_q = np.linalg.norm(q_emb)
        sims = dot / (norm_d * norm_q + 1e-10)

        # Sort descending
        top_indices = np.argsort(sims)[::-1][:n_results]

        res_ids = [ids[i] for i in top_indices]
        res_docs = [docs[i] for i in top_indices]
        res_metas = [metas[i] for i in top_indices]
        res_dists = [float(1.0 - sims[i]) for i in top_indices]

        return {
            "ids": [res_ids],
            "documents": [res_docs],
            "metadatas": [res_metas],
            "distances": [res_dists]
        }

    def get(self) -> Dict[str, Any]:
        docs = []
        metas = []
        ids = []
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, document, metadata FROM records WHERE collection_name = ?", (self.name,))
            for r_id, doc, meta_str in cur.fetchall():
                ids.append(r_id)
                docs.append(doc)
                metas.append(json.loads(meta_str))
        return {"ids": ids, "documents": docs, "metadatas": metas}


class ChromaVectorStore:
    """
    ChromaDB vector store adapter.
    Uses official `chromadb` if installed, or high-performance SQLite Chroma engine.
    """

    def __init__(self, persist_dir: str = settings.CHROMA_PERSIST_DIRECTORY):
        self.persist_dir = persist_dir
        self.db_type = "chromadb"
        self._official_client = None
        self._init_client()

    def _init_client(self):
        os.makedirs(self.persist_dir, exist_ok=True)
        try:
            import chromadb
            self._official_client = chromadb.PersistentClient(path=self.persist_dir)
        except Exception:
            self._official_client = None

    def get_collection(self, role: str):
        role_clean = role.lower().strip().replace("-", "_")
        if self._official_client is not None:
            return self._official_client.get_or_create_collection(
                name=role_clean,
                metadata={"hnsw:space": "cosine"}
            )
        else:
            db_file = os.path.join(self.persist_dir, "chroma.sqlite3")
            return PersistentChromaCollection(name=role_clean, db_path=db_file)

    def save_role_documents(self, role: str, documents: List[Document], embeddings: np.ndarray) -> None:
        collection = self.get_collection(role)
        ids = [f"{role}_{i}_{time.time()}" for i in range(len(documents))]
        texts = [d.page_content for d in documents]
        metadatas = [d.metadata for d in documents]

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings.tolist(),
            metadatas=metadatas
        )

    def search(self, role: str, query_emb: np.ndarray, top_k: int = 10) -> List[Tuple[Dict[str, Any], float]]:
        collection = self.get_collection(role)
        results = collection.query(
            query_embeddings=[query_emb.tolist()],
            n_results=top_k
        )

        matches = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)

            for doc, meta, dist in zip(docs, metas, distances):
                score = max(0.0, 1.0 - dist)
                doc_dict = {"page_content": doc, "metadata": meta}
                matches.append((doc_dict, float(score)))

        return matches

    def get_role_status(self, role: str) -> Tuple[int, int, List[str]]:
        try:
            collection = self.get_collection(role)
            data = collection.get()
            count = len(data.get("ids", []))
            metas = data.get("metadatas", [])
            sources = sorted(list(set(m.get("source", "") for m in metas if m.get("source"))))
            return count, len(sources), sources
        except Exception:
            return 0, 0, []

    def clear_role(self, role: str):
        role_clean = role.lower().strip().replace("-", "_")
        if self._official_client is not None:
            try:
                self._official_client.delete_collection(name=role_clean)
            except Exception:
                pass
        else:
            db_file = os.path.join(self.persist_dir, "chroma.sqlite3")
            col = PersistentChromaCollection(name=role_clean, db_path=db_file)
            col.clear()

    def reset_storage(self):
        if os.path.exists(self.persist_dir):
            shutil.rmtree(self.persist_dir)
        os.makedirs(self.persist_dir, exist_ok=True)
        self._init_client()


# ==============================================================================
# 3. FAISS Vector Store Implementation (Tertiary)
# ==============================================================================

class FAISSVectorStore:
    """
    FAISS vector store adapter.
    Persists role vector files (vectors.npz + documents.json) into faiss_vectors/.
    """

    def __init__(self, persist_dir: str = settings.FAISS_PERSIST_DIRECTORY):
        self.persist_dir = persist_dir
        self.db_type = "faiss"
        os.makedirs(self.persist_dir, exist_ok=True)

    def _role_dir(self, role: str) -> str:
        return os.path.join(self.persist_dir, role.lower().strip())

    def save_role_documents(self, role: str, documents: List[Document], embeddings: np.ndarray) -> None:
        r_dir = self._role_dir(role)
        os.makedirs(r_dir, exist_ok=True)

        emb_file = os.path.join(r_dir, "vectors.npz")
        docs_file = os.path.join(r_dir, "documents.json")

        np.savez_compressed(emb_file, embeddings=embeddings)
        docs_data = [d.to_dict() for d in documents]
        with open(docs_file, "w", encoding="utf-8") as f:
            json.dump(docs_data, f, indent=2)

    def search(self, role: str, query_emb: np.ndarray, top_k: int = 10) -> List[Tuple[Dict[str, Any], float]]:
        r_dir = self._role_dir(role)
        emb_file = os.path.join(r_dir, "vectors.npz")
        docs_file = os.path.join(r_dir, "documents.json")

        if not os.path.exists(emb_file) or not os.path.exists(docs_file):
            return []

        try:
            with np.load(emb_file) as data:
                embeddings = data["embeddings"]
            with open(docs_file, "r", encoding="utf-8") as f:
                documents = json.load(f)
        except Exception:
            return []

        if len(documents) == 0 or len(embeddings) == 0:
            return []

        dot = np.dot(embeddings, query_emb)
        norm_d = np.linalg.norm(embeddings, axis=1)
        norm_q = np.linalg.norm(query_emb)
        sims = dot / (norm_d * norm_q + 1e-10)

        top_indices = np.argsort(sims)[::-1][:top_k]
        matches = []
        for idx in top_indices:
            matches.append((documents[idx], float(sims[idx])))
        return matches

    def get_role_status(self, role: str) -> Tuple[int, int, List[str]]:
        r_dir = self._role_dir(role)
        docs_file = os.path.join(r_dir, "documents.json")
        if not os.path.exists(docs_file):
            return 0, 0, []
        try:
            with open(docs_file, "r", encoding="utf-8") as f:
                docs = json.load(f)
            sources = sorted(list(set(d.get("metadata", {}).get("source", "") for d in docs)))
            return len(docs), len(sources), sources
        except Exception:
            return 0, 0, []

    def clear_role(self, role: str):
        r_dir = self._role_dir(role)
        if os.path.exists(r_dir):
            shutil.rmtree(r_dir)
        os.makedirs(r_dir, exist_ok=True)

    def reset_storage(self):
        if os.path.exists(self.persist_dir):
            shutil.rmtree(self.persist_dir)
        os.makedirs(self.persist_dir, exist_ok=True)


# ==============================================================================
# 4. Master Vector Service (Switchable: PostgreSQL -> ChromaDB -> FAISS via .env)
# ==============================================================================

class VectorService:
    """
    Manages vector databases with runtime/environment switching:
    - Primary: PostgreSQL (pgvector in document_chunks table)
    - Secondary: ChromaDB (persisted in chroma_db/)
    - Tertiary: FAISS (persisted in faiss_vectors/)
    Controlled via VECTOR_DB_TYPE in .env ('postgres', 'chromadb', 'faiss').
    """

    def __init__(self, data_dir: str = settings.DATA_DIR):
        self.data_dir = data_dir
        self.pg_store = PGVectorStore()
        self.chroma_store = ChromaVectorStore(settings.CHROMA_PERSIST_DIRECTORY)
        self.faiss_store = FAISSVectorStore(settings.FAISS_PERSIST_DIRECTORY)

    @property
    def active_db_type(self) -> str:
        """Determines active vector DB from current environment or settings."""
        db_env = os.getenv("VECTOR_DB_TYPE", settings.VECTOR_DB_TYPE).lower().strip()
        if db_env in ["faiss"]:
            return "faiss"
        elif db_env in ["chromadb", "chroma"]:
            return "chromadb"
        return "postgres"

    @property
    def active_store(self):
        """Returns the active vector store instance based on active_db_type."""
        if self.active_db_type == "faiss":
            return self.faiss_store
        elif self.active_db_type == "chromadb":
            return self.chroma_store
        return self.pg_store

    def get_store_by_type(self, db_type: str):
        t = db_type.lower().strip()
        if t == "faiss":
            return self.faiss_store
        elif t in ["chromadb", "chroma"]:
            return self.chroma_store
        return self.pg_store

    def build_vectors(
        self,
        roles: Optional[List[str]] = None,
        chunk_size: int = settings.DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = settings.DEFAULT_CHUNK_OVERLAP,
        reset: bool = True,
        db_type: Optional[str] = None
    ) -> BuildVectorsResponse:
        """
        Builds vector indices for the specified roles.
        Synchronizes target or all vector stores (Postgres, ChromaDB, FAISS).
        """
        target_db = (db_type or self.active_db_type).lower().strip()
        store = self.get_store_by_type(target_db)

        start_time = time.time()
        print(f"\n🚀 Starting Vector Building using backend: '{store.db_type.upper()}'...")
        print(f"📁 Storage: {store.persist_dir}")

        if not os.path.exists(self.data_dir):
            raise FileNotFoundError(f"Data directory not found: {self.data_dir}")

        if reset:
            print(f"🧹 Resetting {store.db_type} storage...")
            store.reset_storage()

        splitter = TextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

        available_roles = [
            d for d in os.listdir(self.data_dir)
            if os.path.isdir(os.path.join(self.data_dir, d))
        ]

        if roles:
            target_roles = [r.lower().strip() for r in roles if r.lower().strip() in available_roles]
        else:
            target_roles = available_roles

        details: Dict[str, RoleVectorStatus] = {}
        total_chunks = 0

        for role in target_roles:
            role_path = os.path.join(self.data_dir, role)
            print(f"\n📂 Processing Role: '{role}' from {role_path}")

            # 1. Load documents
            raw_docs = DocumentLoader.load_role_directory(role_path, role_name=role)
            if not raw_docs:
                details[role] = RoleVectorStatus(
                    role=role,
                    chunks_count=0,
                    documents_count=0,
                    ready=False,
                    file_sources=[],
                    status_message=f"⚠️ No documents found in {role} directory.",
                    db_type=store.db_type
                )
                continue

            file_names = sorted(list(set(d.metadata.get("source", "") for d in raw_docs)))

            # 2. Chunk documents
            chunks = splitter.split_documents(raw_docs)
            if not chunks:
                details[role] = RoleVectorStatus(
                    role=role,
                    chunks_count=0,
                    documents_count=len(raw_docs),
                    ready=False,
                    file_sources=file_names,
                    status_message="⚠️ Splitting produced 0 chunks.",
                    db_type=store.db_type
                )
                continue

            # 3. Generate embeddings
            print(f"✂️ Created {len(chunks)} chunks for role '{role}'. Embedding...")
            texts = [c.page_content for c in chunks]
            embeddings = EmbeddingManager.encode(texts)

            # 4. Save to target store and synchronize others
            store.save_role_documents(role=role, documents=chunks, embeddings=embeddings)

            if not db_type:
                if store != self.pg_store:
                    self.pg_store.save_role_documents(role=role, documents=chunks, embeddings=embeddings)
                if store != self.chroma_store:
                    self.chroma_store.save_role_documents(role=role, documents=chunks, embeddings=embeddings)
                if store != self.faiss_store:
                    self.faiss_store.save_role_documents(role=role, documents=chunks, embeddings=embeddings)

            total_chunks += len(chunks)

            details[role] = RoleVectorStatus(
                role=role,
                chunks_count=len(chunks),
                documents_count=len(raw_docs),
                ready=True,
                file_sources=file_names,
                status_message=f"✅ {len(chunks)} chunks saved in {store.db_type} ({store.persist_dir})",
                db_type=store.db_type
            )

        elapsed = round(time.time() - start_time, 2)
        message = f"Vector building complete in {elapsed}s: {len(target_roles)} roles, {total_chunks} total chunks indexed into {store.db_type.upper()}."
        print(f"\n{message}\n")

        return BuildVectorsResponse(
            status="completed",
            message=message,
            active_vector_db=store.db_type,
            total_roles_processed=len(target_roles),
            total_chunks=total_chunks,
            details=details
        )

    def retrieve_context_for_role(
        self,
        role: str,
        query: str,
        top_k: int = 10
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        Retrieves relevant document chunks from the active vector store (Postgres, ChromaDB, or FAISS).
        Instrumented with distributed tracing span and Prometheus metrics.
        """
        role = role.lower().strip()
        data_roles = settings.ROLE_DATA_MAPPING.get(role, [role])
        store = self.active_store
        t_start = time.time()

        with trace_span(
            f"vector.similarity_search",
            attributes={
                "vector.db_type": store.db_type,
                "vector.role": role,
                "vector.data_roles": ",".join(data_roles),
                "vector.top_k": top_k,
                "vector.query_length": len(query),
            }
        ) as span:
            with trace_span("vector.sentence_transformer_encode"):
                q_emb = EmbeddingManager.encode([query])[0]

            all_matches: List[Tuple[Dict[str, Any], float]] = []

            for data_role in data_roles:
                matches = store.search(role=data_role, query_emb=q_emb, top_k=top_k)
                all_matches.extend(matches)

            all_matches.sort(key=lambda x: x[1], reverse=True)
            result = all_matches[:top_k]

            elapsed_sec = time.time() - t_start
            metrics.record_vector_search(db_type=store.db_type, role=role, duration_sec=elapsed_sec)

            span.attributes["vector.matches_found"] = len(result)
            if result:
                span.attributes["vector.top_similarity_score"] = round(float(result[0][1]), 4)

            obs_logger.debug(
                f"Vector retrieval completed: {len(result)} matches for role '{role}' in {round(elapsed_sec*1000, 2)}ms ({store.db_type})",
                extra={"role": role, "db_type": store.db_type, "matches": len(result)}
            )

            return result

    def index_role_documents(self, role: str) -> int:
        """
        Re-indexes all documents for a single role directory into Postgres, ChromaDB, and FAISS.
        Returns the number of text chunks indexed.
        """
        role_clean = role.lower().strip()
        role_path = os.path.join(self.data_dir, role_clean)
        if not os.path.exists(role_path):
            return 0

        raw_docs = DocumentLoader.load_role_directory(role_path, role_name=role_clean)
        if not raw_docs:
            self.pg_store.clear_role(role_clean)
            self.chroma_store.clear_role(role_clean)
            self.faiss_store.clear_role(role_clean)
            return 0

        splitter = TextSplitter(chunk_size=settings.DEFAULT_CHUNK_SIZE, chunk_overlap=settings.DEFAULT_CHUNK_OVERLAP)
        chunks = splitter.split_documents(raw_docs)
        if not chunks:
            return 0

        texts = [c.page_content for c in chunks]
        embeddings = EmbeddingManager.encode(texts)

        # Update PostgreSQL (Primary)
        self.pg_store.clear_role(role_clean)
        self.pg_store.save_role_documents(role=role_clean, documents=chunks, embeddings=embeddings)

        # Update ChromaDB (Secondary)
        self.chroma_store.clear_role(role_clean)
        self.chroma_store.save_role_documents(role=role_clean, documents=chunks, embeddings=embeddings)

        # Update FAISS (Tertiary)
        self.faiss_store.clear_role(role_clean)
        self.faiss_store.save_role_documents(role=role_clean, documents=chunks, embeddings=embeddings)

        return len(chunks)

    def get_status(self) -> VectorStoreStatusResponse:
        """Inspects status of the active vector database (and lists available backends)."""
        store = self.active_store
        roles_status: Dict[str, RoleVectorStatus] = {}

        all_roles = settings.VALID_ROLES
        for role in all_roles:
            chunks_count, docs_count, sources = store.get_role_status(role)
            ready = chunks_count > 0
            roles_status[role] = RoleVectorStatus(
                role=role,
                chunks_count=chunks_count,
                documents_count=docs_count,
                ready=ready,
                file_sources=sources,
                status_message=f"Ready with {chunks_count} chunks in {store.db_type}" if ready else f"Not indexed in {store.db_type}",
                db_type=store.db_type
            )

        overall_status = "ready" if any(r.ready for r in roles_status.values()) else "not_built"
        return VectorStoreStatusResponse(
            status=overall_status,
            active_vector_db=self.active_db_type,
            primary_vector_db="postgres",
            secondary_vector_db="chromadb",
            tertiary_vector_db="faiss",
            vector_dir=store.persist_dir if hasattr(store, "persist_dir") else "PostgreSQL (pgvector)",
            available_backends=["postgres", "chromadb", "faiss"],
            roles=roles_status
        )


vector_service = VectorService()
