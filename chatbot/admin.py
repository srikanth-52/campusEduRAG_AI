from django.contrib import admin
from .models import ChatHistory

@admin.register(ChatHistory)
class ChatHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'query_snippet', 'created_at')
    list_filter = ('created_at', 'user')
    search_fields = ('query', 'response', 'user__username')

    def query_snippet(self, obj):
        return obj.query[:60]
