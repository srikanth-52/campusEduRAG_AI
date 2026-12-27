
import os
import json
import pickle
import numpy as np
from pathlib import Path
from django.conf import settings
from .embeddings import EmbeddingEngine


class VectorStore:
    """
    Persistent Vector Store for RAG Document Chunks and Metadata.
    Uses writable temporary storage on Vercel.
    """

    def __init__(self, db_dir=None):
        if db_dir:
            self.db_dir = Path(db_dir)
        elif os.getenv("VERCEL"):
            self.db_dir = Path("/tmp/vector_db")
        elif hasattr(settings, "VECTOR_DB_DIR"):
            self.db_dir = Path(settings.VECTOR_DB_DIR)
        else:
            self.db_dir = Path(settings.BASE_DIR) / "vector_db"

        self.db_dir.mkdir(parents=True, exist_ok=True)

        self.chunks_file = self.db_dir / "chunks.json"
        self.engine_file = self.db_dir / "vectorizer.pkl"
        self.vectors_file = self.db_dir / "vectors.npy"

        self.chunks = []
        self.vectors = np.array([])
        self.embedding_engine = EmbeddingEngine()

        self.load()

    def load(self):
        """Loads chunks, fitted vectorizer, and vectors from disk."""
        if self.chunks_file.exists():
            try:
                with open(self.chunks_file, "r", encoding="utf-8") as f:
                    self.chunks = json.load(f)
            except Exception as e:
                print(f"Error loading chunks.json: {e}")
                self.chunks = []

        if self.engine_file.exists() and self.vectors_file.exists():
            try:
                with open(self.engine_file, "rb") as f:
                    self.embedding_engine = pickle.load(f)

                self.vectors = np.load(self.vectors_file)
            except Exception as e:
                print(f"Error loading vector index: {e}")
                self.rebuild_index()

        elif self.chunks:
            self.rebuild_index()

    def save(self):
        """Persists chunks, vectorizer, and vectors to disk."""
        try:
            self.db_dir.mkdir(parents=True, exist_ok=True)

            with open(self.chunks_file, "w", encoding="utf-8") as f:
                json.dump(self.chunks, f, ensure_ascii=False, indent=2)

            with open(self.engine_file, "wb") as f:
                pickle.dump(self.embedding_engine, f)

            if self.vectors.size > 0:
                np.save(self.vectors_file, self.vectors)

        except Exception as e:
            print(f"Error saving vector store: {e}")

    def rebuild_index(self):
        """Re-fits the embedding engine and re-computes vectors."""
        if not self.chunks:
            self.vectors = np.array([])
            self.save()
            return

        corpus = [c["text"] for c in self.chunks]
        self.vectors = self.embedding_engine.fit_transform(corpus)
        self.save()

    def add_chunks(self, new_chunks):
        """Adds chunks and rebuilds the vector index."""
        if not new_chunks:
            return

        existing_ids = {c["id"] for c in self.chunks}

        for chunk in new_chunks:
            if chunk["id"] not in existing_ids:
                self.chunks.append(chunk)
                existing_ids.add(chunk["id"])

        self.rebuild_index()

    def delete_documents_by_metadata(self, key, value):
        """Removes chunks matching a metadata key-value."""
        initial_len = len(self.chunks)

        self.chunks = [
            c for c in self.chunks
            if c.get("metadata", {}).get(key) != value
        ]

        if len(self.chunks) != initial_len:
            self.rebuild_index()

    def similarity_search(
        self,
        query,
        top_k=4,
        department_filter=None,
        doc_type_filter=None,
        min_threshold=0.02
    ):
        """Searches for the most relevant document chunks."""

        if not self.chunks or not self.embedding_engine.is_fitted:
            return []

        query_vec = self.embedding_engine.transform([query])

        if query_vec.size == 0 or self.vectors.size == 0:
            return []

        sims = self.embedding_engine.compute_similarity(
            query_vec, self.vectors
        )

        sorted_indices = np.argsort(sims)[::-1]

        results = []

        for idx in sorted_indices:
            score = float(sims[idx])
            chunk = self.chunks[idx]
            meta = chunk.get("metadata", {})

            if department_filter and department_filter != "ALL":
                chunk_dept = meta.get("department_code", "ALL")

                if chunk_dept != "ALL" and chunk_dept != department_filter:
                    continue

            if doc_type_filter:
                if meta.get("doc_type") != doc_type_filter:
                    continue

            if score >= min_threshold or len(results) == 0:
                results.append({
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "score": round(score, 4),
                    "metadata": meta
                })

            if len(results) >= top_k:
                break

        return results

    def get_stats(self):
        """Returns vector store statistics."""
        return {
            "total_chunks": len(self.chunks),
            "indexed_documents": len(set(
                c.get("metadata", {}).get("doc_id")
                for c in self.chunks
                if c.get("metadata", {}).get("doc_id")
            )),
            "is_fitted": self.embedding_engine.is_fitted,
            "vector_dimension": (
                self.vectors.shape[1]
                if self.vectors.size > 0 else 0
            ),
        }


_vector_store_instance = None


def get_vector_store():
    """Singleton getter for VectorStore."""
    global _vector_store_instance

    if _vector_store_instance is None:
        _vector_store_instance = VectorStore()

    return _vector_store_instance
