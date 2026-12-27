from django.db import models
from django.conf import settings

class Student(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='student_profile'
    )
    roll_number = models.CharField(max_length=30, unique=True, db_index=True)
    department = models.ForeignKey(
        'academics.Department', 
        on_delete=models.CASCADE, 
        related_name='students'
    )
    year = models.PositiveSmallIntegerField(default=1)  # 1, 2, 3, 4
    semester = models.PositiveSmallIntegerField(default=1)  # 1 to 8
    section = models.CharField(max_length=5, default='A')
    batch_year = models.CharField(max_length=20, default='2023-2027')
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=2, choices=GENDER_CHOICES, default='M')
    blood_group = models.CharField(max_length=10, blank=True, null=True)
    parent_name = models.CharField(max_length=150, blank=True, null=True)
    parent_phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    profile_pic = models.ImageField(upload_to='student_photos/', blank=True, null=True)
    cgpa = models.FloatField(default=8.5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['department', 'semester', 'roll_number']

    def __str__(self):
        return f"{self.roll_number} - {self.display_name} ({self.department.code})"

    @property
    def display_name(self):
        return self.user.get_full_name() or self.user.username

    def get_overall_attendance(self):
        from attendance.models import Attendance
        records = Attendance.objects.filter(student=self)
        total = records.count()
        if total == 0:
            return 100.0  # default when no records
        present = records.filter(status__in=['PRESENT', 'ON_DUTY']).count()
        return round((present / total) * 100, 1)

    def get_subject_attendance(self, subject):
        from attendance.models import Attendance
        records = Attendance.objects.filter(student=self, subject=subject)
        total = records.count()
        if total == 0:
            return {'total': 0, 'present': 0, 'percentage': 100.0}
        present = records.filter(status__in=['PRESENT', 'ON_DUTY']).count()
        percentage = round((present / total) * 100, 1)
        return {'total': total, 'present': present, 'percentage': percentage}
