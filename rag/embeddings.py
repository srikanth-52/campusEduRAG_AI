import os
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class EmbeddingEngine:
    """
    Unified Embedding & Similarity Engine supporting TF-IDF vector space,
    with pluggable support for Gemini, OpenAI, or Local Transformer embeddings.
    """
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_df=0.95,
            min_df=1,
            sublinear_tf=True,
            stop_words='english'
        )
        self.is_fitted = False
        self.vocabulary = None

    def fit_transform(self, corpus):
        """Fit vectorizer on a corpus of text chunks and return dense vectors."""
        if not corpus:
            return np.array([])
        matrix = self.vectorizer.fit_transform(corpus)
        self.is_fitted = True
        return matrix.toarray()

    def transform(self, texts):
        """Transform new queries/texts into vector representations."""
        if not self.is_fitted or not texts:
            return np.array([])
        return self.vectorizer.transform(texts).toarray()

    def compute_similarity(self, query_vector, doc_vectors):
        """Compute cosine similarity scores between query and document vectors."""
        if query_vector.size == 0 or doc_vectors.size == 0:
            return np.array([])
        sims = cosine_similarity(query_vector, doc_vectors)
        return sims[0]  # shape (n_docs,)
