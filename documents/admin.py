from django.contrib import admin
from .models import CollegeDocument

@admin.register(CollegeDocument)
class CollegeDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'document_type', 'department', 'subject', 'uploaded_by', 'is_indexed_in_rag', 'chunk_count', 'uploaded_at')
    list_filter = ('document_type', 'department', 'is_indexed_in_rag')
    search_fields = ('title', 'description')
