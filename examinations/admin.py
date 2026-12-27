from django.contrib import admin
from .models import Exam, Marks

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('name', 'semester', 'academic_year', 'start_date', 'end_date')
    list_filter = ('academic_year', 'semester')

@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'exam', 'internal_marks', 'external_marks', 'total_marks', 'grade', 'is_passed')
    list_filter = ('exam', 'subject__department', 'grade', 'is_passed')
    search_fields = ('student__roll_number', 'student__user__first_name', 'subject__name', 'subject__code')
