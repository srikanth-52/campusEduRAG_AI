from .vector_store import get_vector_store

def retrieve_context(query, top_k=4, department_filter=None, doc_type_filter=None):
    """
    Retrieves the most relevant knowledge base chunks and packages them
    into a structured context prompt with verifiable citations.
    """
    vector_store = get_vector_store()
    results = vector_store.similarity_search(
        query=query,
        top_k=top_k,
        department_filter=department_filter,
        doc_type_filter=doc_type_filter
    )

    if not results:
        return {
            'context_text': "",
            'chunks': [],
            'sources': [],
            'has_context': False
        }

    formatted_context_parts = []
    sources = []
    seen_sources = set()

    for idx, res in enumerate(results, 1):
        meta = res.get('metadata', {})
        doc_title = meta.get('title', 'College Knowledge Base')
        doc_type = meta.get('doc_type_display', 'Document')
        dept_name = meta.get('department_name', 'General')
        file_url = meta.get('file_url', '')

        # Format context block
        block = f"[Source {idx}: {doc_title} ({doc_type}) - {dept_name}]\n{res['text']}\n"
        formatted_context_parts.append(block)

        source_key = (doc_title, doc_type)
        if source_key not in seen_sources:
            seen_sources.add(source_key)
            sources.append({
                'title': doc_title,
                'doc_type': doc_type,
                'department': dept_name,
                'score': res['score'],
                'file_url': file_url,
            })

    context_text = "\n---\n".join(formatted_context_parts)

    return {
        'context_text': context_text,
        'chunks': results,
        'sources': sources,
        'has_context': True
    }
