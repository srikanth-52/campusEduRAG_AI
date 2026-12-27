from django.db import models

class Department(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=15, unique=True)  # e.g., CSE, ECE, MECH, IT
    description = models.TextField(blank=True, null=True)
    hod = models.ForeignKey(
        'faculty.Faculty', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='headed_department'
    )
    established_year = models.PositiveIntegerField(default=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def faculty_count(self):
        return self.faculty_members.count()

    @property
    def student_count(self):
        return self.students.count()

class Course(models.Model):
    DEGREE_CHOICES = (
        ('BTECH', 'Bachelor of Technology (B.Tech)'),
        ('MTECH', 'Master of Technology (M.Tech)'),
        ('MCA', 'Master of Computer Applications (MCA)'),
        ('MBA', 'Master of Business Administration (MBA)'),
    )
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='courses')
    name = models.CharField(max_length=150)
    degree_type = models.CharField(max_length=20, choices=DEGREE_CHOICES, default='BTECH')
    duration_years = models.PositiveSmallIntegerField(default=4)
    total_semesters = models.PositiveSmallIntegerField(default=8)

    def __str__(self):
        return f"{self.name} ({self.get_degree_type_display()})"

class Subject(models.Model):
    code = models.CharField(max_length=20, unique=True)  # e.g. CS301
    name = models.CharField(max_length=150)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='subjects')
    semester = models.PositiveSmallIntegerField(default=1)  # 1 to 8
    credits = models.PositiveSmallIntegerField(default=3)
    syllabus_description = models.TextField(blank=True, null=True)
    is_elective = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['semester', 'code']

    def __str__(self):
        return f"[{self.code}] {self.name} (Sem {self.semester})"

class Timetable(models.Model):
    DAYS_OF_WEEK = (
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
        ('SAT', 'Saturday'),
    )

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='timetables')
    semester = models.PositiveSmallIntegerField(default=1)
    section = models.CharField(max_length=5, default='A')
    day_of_week = models.CharField(max_length=5, choices=DAYS_OF_WEEK)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetable_entries')
    faculty = models.ForeignKey(
        'faculty.Faculty', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='timetable_classes'
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    room_number = models.CharField(max_length=30, default='LH-101')

    class Meta:
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.get_day_of_week_display()} | {self.subject.code} | {self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')} ({self.room_number})"
