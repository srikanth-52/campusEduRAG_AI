from django.contrib import admin
from .models import Message

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'category', 'sender', 'recipient', 'recipient_role', 'is_read', 'created_at')
    list_filter = ('category', 'recipient_role', 'is_read', 'created_at')
    search_fields = ('subject', 'body', 'sender__username', 'recipient__username')
