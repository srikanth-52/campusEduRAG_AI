from .retriever import retrieve_context
from .llm import generate_answer

def query_rag(query, user=None, department_filter=None, doc_type_filter=None, top_k=4):
    """
    Main entry point for RAG AI Assistant.
    1. Retrieves top matching context chunks and verified source citations.
    2. Builds grounded prompt and invokes LLM (Gemini / Groq / OpenAI / Local).
    3. Persists conversation to ChatHistory if user is logged in.
    4. Returns generated answer along with document sources.
    """
    if not query or not query.strip():
        return {
            'answer': "Please ask a question regarding courses, syllabus, examination rules, attendance, or college notices.",
            'sources': [],
            'query': query,
            'has_context': False
        }

    # Extract user profile hints if available
    user_info = None
    if user and user.is_authenticated:
        dept_name = 'General'
        if user.is_student_role and hasattr(user, 'student_profile'):
            dept_name = user.student_profile.department.name
            if not department_filter:
                department_filter = user.student_profile.department.code
        elif user.is_faculty_role and hasattr(user, 'faculty_profile'):
            dept_name = user.faculty_profile.department.name

        user_info = {
            'name': user.display_name,
            'role': user.get_role_display(),
            'dept': dept_name
        }

    # 1. Retrieve relevant context
    retrieval_result = retrieve_context(
        query=query,
        top_k=top_k,
        department_filter=department_filter,
        doc_type_filter=doc_type_filter
    )

    context_text = retrieval_result['context_text']
    sources = retrieval_result['sources']
    has_context = retrieval_result['has_context']

    # 2. Generate answer
    answer = generate_answer(
        query=query,
        context=context_text,
        user_info=user_info
    )

    # 3. Log to ChatHistory
    if user and user.is_authenticated:
        try:
            from chatbot.models import ChatHistory
            ChatHistory.objects.create(
                user=user,
                query=query,
                response=answer,
                sources=sources
            )
        except Exception as e:
            print(f"Error logging chat history: {e}")

    return {
        'answer': answer,
        'sources': sources,
        'query': query,
        'has_context': has_context,
        'chunks_matched': len(retrieval_result['chunks'])
    }
