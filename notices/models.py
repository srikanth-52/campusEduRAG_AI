from django.db import models
from django.conf import settings

class Notice(models.Model):
    CATEGORY_CHOICES = (
        ('ACADEMIC', 'Academic Schedule & Classes'),
        ('EXAM', 'Examinations & Results'),
        ('EVENT', 'College Events & Workshops'),
        ('HOLIDAY', 'Holidays & Vacations'),
        ('PLACEMENT', 'Training & Placements'),
        ('GENERAL', 'General Notice'),
    )

    AUDIENCE_CHOICES = (
        ('ALL', 'Everyone (Students & Faculty)'),
        ('STUDENTS', 'Students Only'),
        ('FACULTY', 'Faculty Only'),
        ('DEPT_ONLY', 'Department Specific'),
    )

    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='GENERAL')
    target_audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default='ALL')
    department = models.ForeignKey(
        'academics.Department', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='notices'
    )
    attachment = models.FileField(upload_to='notices/', blank=True, null=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='posted_notices'
    )
    is_pinned = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title}"
