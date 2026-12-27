from django.db import models

class Exam(models.Model):
    EXAM_TYPE_CHOICES = (
        ('SEMESTER_END', 'Semester End Regular Examination (SEE)'),
        ('MID_TERM_1', 'Mid-Term Examination 1'),
        ('MID_TERM_2', 'Mid-Term Examination 2'),
        ('LAB_PRACTICAL', 'End-Semester Lab Practicals'),
        ('SUPPLEMENTARY', 'Supplementary / Backlog Examination'),
    )

    name = models.CharField(max_length=100)  # e.g. Mid Term 1, Mid Term 2, Semester End Regular
    exam_type = models.CharField(max_length=30, choices=EXAM_TYPE_CHOICES, default='SEMESTER_END')
    academic_year = models.CharField(max_length=20, default='2024-2025')
    semester = models.PositiveSmallIntegerField(default=1)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    max_internal_marks = models.PositiveIntegerField(default=30)
    max_external_marks = models.PositiveIntegerField(default=70)
    
    # Official Result Declaration Control by Administration
    is_published = models.BooleanField(default=True, help_text="Declared and visible to students in Results tab")
    declared_at = models.DateTimeField(blank=True, null=True)
    declaration_note = models.CharField(max_length=255, blank=True, null=True, help_text="e.g. Official Results Declared by Examination Cell")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-academic_year', 'semester', 'name']

    def __str__(self):
        status = "Published" if self.is_published else "Draft"
        return f"{self.name} (Sem {self.semester}, {self.academic_year}) - [{status}]"

class MarksSubmissionBatch(models.Model):
    STATUS_CHOICES = (
        ('DRAFT', 'Draft - In Progress by Faculty'),
        ('SUBMITTED_TO_HOD', 'Submitted to HOD - Awaiting Department Verification'),
        ('APPROVED_BY_HOD', 'Approved by HOD & Forwarded to Exam Branch'),
        ('RETURNED_BY_HOD', 'Returned to Faculty by HOD for Correction'),
        ('SUBMITTED_TO_ADMIN', 'Compiled by Exam Branch - Awaiting Admin Approval'),
        ('RETURNED_BY_ADMIN', 'Returned to Exam Branch by Admin for Revision'),
        ('APPROVED_AND_PUBLISHED', 'Verified, Approved & Published by Admin'),
        # Legacy status support
        ('SUBMITTED', 'Submitted - In Review'),
        ('VERIFIED_AND_POSTED', 'Verified & Officially Posted'),
        ('RETURNED', 'Returned for Correction'),
    )

    subject = models.ForeignKey(
        'academics.Subject', 
        on_delete=models.CASCADE, 
        related_name='submission_batches'
    )
    exam = models.ForeignKey(
        Exam, 
        on_delete=models.CASCADE, 
        related_name='submission_batches'
    )
    faculty = models.ForeignKey(
        'faculty.Faculty', 
        on_delete=models.CASCADE, 
        related_name='submission_batches'
    )
    status = models.CharField(max_length=35, choices=STATUS_CHOICES, default='DRAFT')
    is_locked = models.BooleanField(default=False, help_text="Locked for faculty editing once submitted to HOD or published")
    
    # Faculty -> HOD Tracking
    submitted_at = models.DateTimeField(blank=True, null=True)
    submitted_to_hod_at = models.DateTimeField(blank=True, null=True)
    hod_reviewer = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='hod_reviewed_batches'
    )
    hod_reviewed_at = models.DateTimeField(blank=True, null=True)
    hod_remarks = models.TextField(blank=True, null=True)

    # HOD -> Exam Branch Tracking
    exam_branch_reviewer = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='exam_branch_reviewed_batches'
    )
    exam_branch_submitted_at = models.DateTimeField(blank=True, null=True)
    exam_branch_remarks = models.TextField(blank=True, null=True)

    # Exam Branch -> Admin Tracking
    verified_by = models.ForeignKey(
        'accounts.User', 
        on_delete=models.SET_NULL, 
        blank=True, 
        null=True, 
        related_name='verified_mark_batches'
    )
    verified_at = models.DateTimeField(blank=True, null=True)
    admin_approver = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='admin_approved_batches'
    )
    admin_approved_at = models.DateTimeField(blank=True, null=True)
    admin_remarks = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('subject', 'exam', 'faculty')
        ordering = ['-submitted_at', '-created_at']

    def __str__(self):
        return f"{self.subject.code} - {self.exam.name} ({self.faculty.user.get_full_name() or self.faculty.user.username}) [{self.status}]"

class Marks(models.Model):
    GRADE_CHOICES = (
        ('O', 'Outstanding (10)'),
        ('A+', 'Excellent (9)'),
        ('A', 'Very Good (8)'),
        ('B+', 'Good (7)'),
        ('B', 'Above Average (6)'),
        ('C', 'Average (5)'),
        ('P', 'Pass (4)'),
        ('F', 'Fail (0)'),
        ('AB', 'Absent (0)'),
    )

    VERIFICATION_STATUS_CHOICES = (
        ('DRAFT', 'Draft - In Progress'),
        ('SUBMITTED_TO_HOD', 'Submitted to HOD for Verification'),
        ('APPROVED_BY_HOD', 'Approved by HOD & Forwarded to Exam Branch'),
        ('RETURNED_BY_HOD', 'Returned to Faculty by HOD for Correction'),
        ('SUBMITTED_TO_ADMIN', 'Compiled by Exam Branch - Pending Admin Approval'),
        ('RETURNED_BY_ADMIN', 'Returned to Exam Branch by Admin for Revision'),
        ('APPROVED_AND_PUBLISHED', 'Verified, Approved & Published by Admin'),
        # Legacy status support
        ('SUBMITTED', 'Submitted for Admin Verification'),
        ('VERIFIED_AND_POSTED', 'Verified & Posted by Admin'),
        ('RETURNED', 'Returned for Correction'),
    )

    student = models.ForeignKey(
        'students.Student', 
        on_delete=models.CASCADE, 
        related_name='marks_records'
    )
    subject = models.ForeignKey(
        'academics.Subject', 
        on_delete=models.CASCADE, 
        related_name='marks_records'
    )
    exam = models.ForeignKey(
        Exam, 
        on_delete=models.CASCADE, 
        related_name='marks_records'
    )
    batch = models.ForeignKey(
        MarksSubmissionBatch,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='marks_records'
    )
    internal_marks = models.FloatField(default=0.0)
    external_marks = models.FloatField(default=0.0)
    total_marks = models.FloatField(default=0.0)
    grade = models.CharField(max_length=5, choices=GRADE_CHOICES, default='A')
    grade_point = models.FloatField(default=8.0)
    is_passed = models.BooleanField(default=True)

    # Multi-Stage Verification & Admin Posting
    verification_status = models.CharField(
        max_length=35, 
        choices=VERIFICATION_STATUS_CHOICES, 
        default='APPROVED_AND_PUBLISHED'
    )
    is_posted = models.BooleanField(
        default=True, 
        help_text="True when verified & officially published by Admin for student view"
    )
    is_locked = models.BooleanField(
        default=False,
        help_text="Locked once officially published"
    )

    # Multi-tier Actor Tracking
    submitted_by_faculty = models.ForeignKey(
        'faculty.Faculty',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='submitted_marks'
    )
    approved_by_hod = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='hod_approved_marks'
    )
    compiled_by_exam_branch = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='exam_branch_compiled_marks'
    )
    verified_by_admin = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='verified_marks'
    )
    verified_at = models.DateTimeField(blank=True, null=True)
    published_at = models.DateTimeField(blank=True, null=True)
    admin_remarks = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'subject', 'exam')
        ordering = ['student__roll_number', 'subject__code']

    def __str__(self):
        return f"{self.student.roll_number} - {self.subject.code} - {self.exam.name}: {self.total_marks} ({self.grade}) [{self.verification_status}]"

    @staticmethod
    def calculate_grade(total):
        if total >= 90:
            return 'O'
        elif total >= 80:
            return 'A+'
        elif total >= 70:
            return 'A'
        elif total >= 60:
            return 'B+'
        elif total >= 50:
            return 'B'
        elif total >= 40:
            return 'C'
        else:
            return 'F'

    def save(self, *args, **kwargs):
        self.total_marks = self.internal_marks + self.external_marks
        self.grade = self.calculate_grade(self.total_marks)
        grade_points_map = {'O': 10.0, 'A+': 9.0, 'A': 8.0, 'B+': 7.0, 'B': 6.0, 'C': 5.0, 'P': 4.0, 'F': 0.0, 'AB': 0.0}
        self.grade_point = grade_points_map.get(self.grade, 0.0)
        self.is_passed = (self.total_marks >= 40.0 and (self.external_marks >= 25.0 if self.external_marks > 0 else True))
        super().save(*args, **kwargs)

