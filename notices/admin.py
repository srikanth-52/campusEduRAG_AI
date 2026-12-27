from django.contrib import admin
from .models import Notice

@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'target_audience', 'department', 'posted_by', 'is_pinned', 'is_active', 'created_at')
    list_filter = ('category', 'target_audience', 'department', 'is_pinned', 'is_active')
    search_fields = ('title', 'content')
