from django.contrib import admin
from .models import Department, Course, Subject, Timetable

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'hod', 'established_year')
    search_fields = ('code', 'name')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'degree_type', 'department', 'duration_years')
    list_filter = ('degree_type', 'department')

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'semester', 'credits', 'is_elective')
    list_filter = ('department', 'semester', 'is_elective')
    search_fields = ('code', 'name')

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('department', 'semester', 'section', 'day_of_week', 'subject', 'faculty', 'start_time', 'end_time', 'room_number')
    list_filter = ('department', 'semester', 'day_of_week')
