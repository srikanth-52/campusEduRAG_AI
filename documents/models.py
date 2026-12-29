
from django.db import models
from django.conf import settings

from documents.storage import SupabaseStorage, document_upload_path


class CollegeDocument(models.Model):

    DOCUMENT_TYPES = (
        ('REGULATIONS', 'Academic Regulations & Policies'),
        ('SYLLABUS', 'Course Syllabus'),
        ('EXAM_POLICY', 'Examination Guidelines & Grading Rules'),
        ('FEE_STRUCTURE', 'Fee Structure & Scholarships'),
        ('ACADEMIC_CALENDAR', 'Academic Calendar & Schedules'),
        ('LECTURE_NOTES', 'Lecture Notes & Study Material'),
        ('LAB_MANUAL', 'Lab Manual / Practical Guidelines'),
        ('PREVIOUS_PAPER', 'Previous Year Question Papers'),
        ('PLACEMENT_GUIDELINES', 'Placement & Internship Policy'),
        ('FAQ', 'General College Information & FAQs'),
        ('NOTICE', 'Official Circular / Announcement'),
        ('OTHER', 'General Document'),
    )

    title = models.CharField(max_length=200)

    document_type = models.CharField(
        max_length=30,
        choices=DOCUMENT_TYPES,
        default='OTHER'
    )

    department = models.ForeignKey(
        'academics.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )

    subject = models.ForeignKey(
        'academics.Subject',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )

    file = models.FileField(
        storage=SupabaseStorage(),
        upload_to=document_upload_path
    )

    description = models.TextField(blank=True, null=True)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_documents'
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    is_indexed_in_rag = models.BooleanField(default=False)

    chunk_count = models.PositiveIntegerField(default=0)

    indexed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} [{self.get_document_type_display()}]"

    @property
    def file_extension(self):
        if self.file and self.file.name:
            return self.file.name.split('.')[-1].upper()

        return "UNKNOWN"
