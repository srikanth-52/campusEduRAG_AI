from django.db import models
from django.conf import settings

class ChatHistory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='chat_queries'
    )
    query = models.TextField()
    response = models.TextField()
    sources = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Chat Histories'

    def __str__(self):
        return f"{self.user.username}: {self.query[:40]}... ({self.created_at.strftime('%d-%b %H:%M')})"
