from django.db import models
from django.conf import settings

class Faculty(models.Model):
    DESIGNATION_CHOICES = (
        ('HOD', 'Head of Department (HOD)'),
        ('PROFESSOR', 'Professor'),
        ('ASSOC_PROF', 'Associate Professor'),
        ('ASST_PROF', 'Assistant Professor'),
        ('LECTURER', 'Lecturer'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='faculty_profile'
    )
    employee_id = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey(
        'academics.Department', 
        on_delete=models.CASCADE, 
        related_name='faculty_members'
    )
    designation = models.CharField(max_length=30, choices=DESIGNATION_CHOICES, default='ASST_PROF')
    qualification = models.CharField(max_length=150, default='M.Tech, Ph.D')
    specialization = models.CharField(max_length=200, blank=True, null=True)
    assigned_subjects = models.ManyToManyField(
        'academics.Subject', 
        blank=True, 
        related_name='assigned_faculty'
    )
    profile_pic = models.ImageField(upload_to='faculty_photos/', blank=True, null=True)
    joining_date = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Faculty'
        ordering = ['department', 'designation', 'user__first_name']

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.get_designation_display()} ({self.department.code})"

    @property
    def is_hod(self):
        return self.designation == 'HOD' or self.user.role == 'HOD'

    @property
    def display_name(self):
        return self.user.get_full_name() or self.user.username
