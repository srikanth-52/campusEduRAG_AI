import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .models import ChatHistory
from rag.rag_pipeline import query_rag

@login_required
def chat_view(request):
    """Full-screen interactive RAG Chat Assistant page."""
    history = ChatHistory.objects.filter(user=request.user).order_by('created_at')[:30]
    
    # Suggested quick questions
    suggested_queries = [
        "What is the minimum attendance required to write semester exams?",
        "What are the core subjects for CSE 3rd Semester?",
        "What is the policy for fee payment and late fee fine?",
        "How is SGPA and CGPA calculated?",
        "What is the grading scale and passing marks?",
        "What are the hostel rules and gate closure timings?",
    ]

    return render(request, 'chatbot/chat.html', {
        'history': history,
        'suggested_queries': suggested_queries,
    })

@csrf_exempt
def api_ask_view(request):
    """AJAX API endpoint for RAG Question Answering."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)

    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception:
        body = request.POST

    query = body.get('query', '').strip()
    if not query:
        return JsonResponse({'error': 'Query text is required'}, status=400)

    dept_filter = body.get('department')
    doc_type_filter = body.get('doc_type')

    user = request.user if request.user.is_authenticated else None

    # Run RAG Query
    result = query_rag(
        query=query,
        user=user,
        department_filter=dept_filter,
        doc_type_filter=doc_type_filter
    )

    return JsonResponse({
        'success': True,
        'answer': result['answer'],
        'sources': result['sources'],
        'query': query,
        'has_context': result['has_context'],
    })

@login_required
def api_clear_history_view(request):
    """Clear chat history for current user."""
    if request.method == 'POST':
        ChatHistory.objects.filter(user=request.user).delete()
        return JsonResponse({'success': True, 'message': 'Chat history cleared'})
    return JsonResponse({'error': 'POST required'}, status=405)
