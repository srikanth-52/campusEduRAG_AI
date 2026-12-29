from threading import RLock

from django.db import transaction
from django.db.models import Count, Max
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from rag.models import RAGChunk


class VectorStore:
    """
    PostgreSQL-backed Vector Store for serverless deployments (Vercel + Supabase).
    Stores chunk text and metadata in `rag_ragchunk` and rebuilds TF-IDF vectors in memory.
    """

    def __init__(self):
        self.chunks = []
        self.vectorizer = None
        self.vectors = None
        self._signature = None
        self.lock = RLock()
        self.load()

    def _current_db_signature(self):
        agg = RAGChunk.objects.aggregate(total=Count("id"), max_id=Max("id"))
        return (agg["total"] or 0, agg["max_id"] or 0)

    def _ensure_fresh(self):
        """Reload chunks from PostgreSQL if another serverless instance updated them."""
        try:
            sig = self._current_db_signature()
        except Exception:
            return
        if sig != self._signature:
            self.load()

    def load(self):
        with self.lock:
            rows = list(
                RAGChunk.objects.all().values(
                    "chunk_id",
                    "document_id",
                    "text",
                    "metadata",
                )
            )

            self.chunks = [
                {
                    "id": row["chunk_id"],
                    "text": row["text"],
                    "metadata": row["metadata"] or {},
                    "document_id": row["document_id"],
                }
                for row in rows
            ]
            self._signature = self._current_db_signature()
            self.rebuild_index()

    def save(self):
        # Chunks are persisted in PostgreSQL via add_chunks/delete_documents_by_metadata.
        return

    def rebuild_index(self):
        with self.lock:
            texts = [chunk["text"] for chunk in self.chunks]

            if not texts:
                self.vectorizer = None
                self.vectors = None
                return

            vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                max_df=0.95,
                min_df=1,
                sublinear_tf=True,
                stop_words="english",
            )

            try:
                vectors = vectorizer.fit_transform(texts)
            except ValueError:
                self.vectorizer = None
                self.vectors = None
                return

            self.vectorizer = vectorizer
            self.vectors = vectors

    def add_chunks(self, chunks, rebuild=True):
        if not chunks:
            return

        with self.lock:
            with transaction.atomic():
                for chunk in chunks:
                    metadata = chunk.get("metadata") or {}
                    document_id = metadata.get("doc_id")

                    if document_id is None:
                        raise ValueError("Every chunk must contain metadata.doc_id.")

                    RAGChunk.objects.update_or_create(
                        chunk_id=str(chunk["id"]),
                        defaults={
                            "document_id": int(document_id),
                            "text": chunk["text"],
                            "metadata": metadata,
                        },
                    )

            if rebuild:
                self.load()

    def delete_documents_by_metadata(self, key_or_filter, value=None, rebuild=True):
        if not key_or_filter:
            return

        if isinstance(key_or_filter, dict):
            metadata_filter = key_or_filter
        else:
            metadata_filter = {key_or_filter: value}

        with self.lock:
            RAGChunk.objects.filter(metadata__contains=metadata_filter).delete()
            if rebuild:
                self.load()

    def similarity_search(
        self,
        query,
        top_k=4,
        department_filter=None,
        doc_type_filter=None,
        min_threshold=0.02,
    ):
        if not query or not query.strip():
            return []

        with self.lock:
            self._ensure_fresh()
            if not self.chunks or self.vectorizer is None or self.vectors is None:
                return []

            query_vector = self.vectorizer.transform([query])
            scores = cosine_similarity(query_vector, self.vectors).flatten()
            sorted_indices = scores.argsort()[::-1]

            results = []
            for index in sorted_indices:
                score = float(scores[index])
                chunk = self.chunks[index]
                metadata = chunk.get("metadata") or {}

                if department_filter and department_filter != "ALL":
                    chunk_dept = (
                        metadata.get("department_code")
                        or metadata.get("department")
                        or "ALL"
                    )
                    if chunk_dept != "ALL" and str(chunk_dept) != str(department_filter):
                        continue

                if doc_type_filter and str(metadata.get("doc_type")) != str(doc_type_filter):
                    continue

                if score >= min_threshold or len(results) == 0:
                    results.append(
                        {
                            "id": chunk["id"],
                            "text": chunk["text"],
                            "score": round(score, 4),
                            "metadata": metadata,
                        }
                    )

                if len(results) >= top_k:
                    break

            return results

    def get_stats(self):
        with self.lock:
            self._ensure_fresh()
            indexed_count = len({chunk["document_id"] for chunk in self.chunks})
            vector_dim = (
                int(self.vectors.shape[1]) if self.vectors is not None else 0
            )
            return {
                "total_chunks": len(self.chunks),
                "indexed_documents": indexed_count,
                "total_documents": indexed_count,
                "is_fitted": self.vectorizer is not None,
                "vector_dimension": vector_dim,
            }


_vector_store = None
_vector_store_lock = RLock()


def get_vector_store():
    global _vector_store

    with _vector_store_lock:
        if _vector_store is None:
            _vector_store = VectorStore()
        return _vector_store
