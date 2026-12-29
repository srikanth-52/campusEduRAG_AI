# RAG Module initialization (lazy import to avoid AppRegistryNotReady)
__all__ = ['query_rag']


def __getattr__(name):
    if name == 'query_rag':
        from .rag_pipeline import query_rag
        return query_rag
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
