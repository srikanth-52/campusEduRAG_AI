from django.db import models
from django.conf import settings

class Message(models.Model):
    CATEGORY_CHOICES = (
        ('GENERAL', 'General Inquiry'),
        ('ACADEMIC', 'Academic Support & Doubts'),
        ('ATTENDANCE', 'Attendance & Leave Request'),
        ('GRIEVANCE', 'Grievance / Feedback'),
        ('ADMIN_SUPPORT', 'Administrative & Fee Support'),
        ('HOD_CIRCULAR', 'Department Advisory / Circular'),
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='sent_messages',
        on_delete=models.CASCADE
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='received_messages',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Target recipient user. If empty, target is department/role broadcast."
    )
    recipient_role = models.CharField(
        max_length=20,
        choices=(
            ('ADMIN', 'College Administration (Admin)'),
            ('HOD', 'Head of Department (HOD)'),
            ('FACULTY', 'Faculty Member'),
            ('STUDENT', 'Student'),
        ),
        blank=True,
        null=True
    )
    department = models.ForeignKey(
        'academics.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages'
    )
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default='GENERAL'
    )
    subject = models.CharField(max_length=255)
    body = models.TextField()
    attachment = models.FileField(upload_to='message_attachments/', blank=True, null=True)
    
    parent_message = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['sender', 'created_at']),
        ]

    def __str__(self):
        recip_name = self.recipient.display_name if self.recipient else f"Role: {self.recipient_role}"
        return f"[{self.get_category_display()}] {self.subject} ({self.sender.display_name} -> {recip_name})"

    @property
    def category_badge_class(self):
        mapping = {
            'GENERAL': 'bg-secondary',
            'ACADEMIC': 'bg-primary',
            'ATTENDANCE': 'bg-warning text-dark',
            'GRIEVANCE': 'bg-danger',
            'ADMIN_SUPPORT': 'bg-info text-dark',
            'HOD_CIRCULAR': 'bg-purple-subtle text-purple border',
        }
        return mapping.get(self.category, 'bg-primary')

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])
