from django.db import models

class Attendance(models.Model):
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LATE', 'Late'),
        ('ON_DUTY', 'On Duty / Medical'),
    )

    student = models.ForeignKey(
        'students.Student', 
        on_delete=models.CASCADE, 
        related_name='attendance_records'
    )
    subject = models.ForeignKey(
        'academics.Subject', 
        on_delete=models.CASCADE, 
        related_name='attendance_records'
    )
    faculty = models.ForeignKey(
        'faculty.Faculty', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='marked_attendances'
    )
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PRESENT')
    remarks = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'subject', 'date')
        ordering = ['-date', 'student__roll_number']

    def __str__(self):
        return f"{self.student.roll_number} - {self.subject.code} on {self.date}: {self.get_status_display()}"
