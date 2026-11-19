import os
import csv
from typing import List, Dict, Any, Optional


class Document:
    """Represents a text chunk with page content and associated metadata."""

    def __init__(self, page_content: str, metadata: Optional[Dict[str, Any]] = None):
        self.page_content = page_content
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_content": self.page_content,
            "metadata": self.metadata
        }

    def __repr__(self) -> str:
        return f"Document(page_content='{self.page_content[:50]}...', metadata={self.metadata})"


class DocumentLoader:
    """Loads and formats documents (.md, .txt, .csv) for vector indexing."""

    @staticmethod
    def load_markdown(file_path: str, role: str) -> List[Document]:
        """Loads a Markdown file into Document objects."""
        if not os.path.exists(file_path):
            return []

        filename = os.path.basename(file_path)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(file_path, "r", encoding="latin-1") as f:
                content = f.read()

        if not content.strip():
            return []

        return [Document(
            page_content=content.strip(),
            metadata={
                "source": filename,
                "file_path": file_path,
                "file_type": "markdown",
                "role": role
            }
        )]

    @staticmethod
    def load_csv(file_path: str, role: str) -> List[Document]:
        """Loads a CSV file and converts each row into a descriptive semantic record."""
        if not os.path.exists(file_path):
            return []

        filename = os.path.basename(file_path)
        docs = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row_idx, row in enumerate(reader):
                    fields = [f"{k.replace('_', ' ').title()}: {v}" for k, v in row.items() if v]
                    row_text = f"Record {row_idx + 1} from {filename}: " + " | ".join(fields)

                    docs.append(Document(
                        page_content=row_text,
                        metadata={
                            "source": filename,
                            "file_path": file_path,
                            "file_type": "csv",
                            "row_index": row_idx + 1,
                            "role": role
                        }
                    ))
        except Exception as e:
            print(f"Error loading CSV {file_path}: {e}")

        return docs

    @classmethod
    def load_role_directory(cls, role_dir_path: str, role_name: str) -> List[Document]:
        """Loads all .md, .txt, and .csv files from a role directory."""
        if not os.path.exists(role_dir_path) or not os.path.isdir(role_dir_path):
            return []

        documents = []
        for fname in sorted(os.listdir(role_dir_path)):
            fpath = os.path.join(role_dir_path, fname)
            if not os.path.isfile(fpath):
                continue

            if fname.endswith(".md") or fname.endswith(".txt"):
                docs = cls.load_markdown(fpath, role=role_name)
                documents.extend(docs)
            elif fname.endswith(".csv"):
                docs = cls.load_csv(fpath, role=role_name)
                documents.extend(docs)

        return documents


class TextSplitter:
    """Recursively splits text documents into overlapping chunks."""

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = ["\n\n", "\n", ". ", " ", ""]

    def split_text(self, text: str) -> List[str]:
        """Splits a single text string into chunks."""
        text = text.strip()
        if not text:
            return []

        if len(text) <= self.chunk_size:
            return [text]

        return self._recursive_split(text, self.separators)

    def _recursive_split(self, text: str, separators: List[str]) -> List[str]:
        if not separators or len(text) <= self.chunk_size:
            return [text] if text else []

        sep = separators[0]
        splits = text.split(sep)
        chunks = []
        current_chunk = ""

        for part in splits:
            candidate = f"{current_chunk}{sep}{part}" if current_chunk else part
            if len(candidate) <= self.chunk_size:
                current_chunk = candidate
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                if len(part) > self.chunk_size:
                    sub_chunks = self._recursive_split(part, separators[1:])
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = part

        if current_chunk:
            chunks.append(current_chunk.strip())

        return self._merge_with_overlap(chunks)

    def _merge_with_overlap(self, chunks: List[str]) -> List[str]:
        if len(chunks) <= 1 or self.chunk_overlap <= 0:
            return chunks

        overlapped = []
        for i, chunk in enumerate(chunks):
            if i > 0:
                prev_tail = chunks[i - 1][-self.chunk_overlap:]
                chunk = f"{prev_tail} {chunk}"
            overlapped.append(chunk)
        return overlapped

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """Splits a list of Documents into chunked Documents."""
        chunked = []
        for doc in documents:
            chunks = self.split_text(doc.page_content)
            for idx, chunk in enumerate(chunks):
                if chunk.strip():
                    meta = doc.metadata.copy()
                    meta["chunk_id"] = idx
                    chunked.append(Document(page_content=chunk.strip(), metadata=meta))
        return chunked
