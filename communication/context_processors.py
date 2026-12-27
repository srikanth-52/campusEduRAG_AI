from django.db.models import Q
from .models import Message

def unread_messages_processor(request):
    """Global context processor providing unread message count for the authenticated user."""
    if request.user.is_authenticated:
        if request.user.is_admin_role or request.user.is_superuser:
            count = Message.objects.filter(
                Q(recipient=request.user) | Q(recipient_role='ADMIN', recipient__isnull=True),
                is_read=False
            ).count()
        else:
            count = Message.objects.filter(recipient=request.user, is_read=False).count()
        return {'unread_messages_count': count}
    return {'unread_messages_count': 0}
