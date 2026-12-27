from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import CollegeDocument
from .document_processor import process_and_index_document
from accounts.decorators import admin_required

@login_required
def document_list_view(request):
    doc_type = request.GET.get('type')
    dept_id = request.GET.get('dept')
    search = request.GET.get('q')

    docs = CollegeDocument.objects.all().select_related('department', 'subject', 'uploaded_by')

    if doc_type:
        docs = docs.filter(document_type=doc_type)
    if dept_id:
        docs = docs.filter(department_id=dept_id)
    if search:
        docs = docs.filter(title__icontains=search)

    return render(request, 'documents/list.html', {
        'documents': docs,
        'doc_types': CollegeDocument.DOCUMENT_TYPES,
        'selected_type': doc_type,
        'search': search,
    })

@admin_required
def reindex_document_view(request, doc_id):
    doc = get_object_or_404(CollegeDocument, id=doc_id)
    try:
        count = process_and_index_document(doc)
        messages.success(request, f"Successfully re-indexed '{doc.title}' into RAG ({count} chunks).")
    except Exception as e:
        messages.error(request, f"Error re-indexing document: {e}")
    return redirect(request.META.get('HTTP_REFERER', 'administration:documents'))
