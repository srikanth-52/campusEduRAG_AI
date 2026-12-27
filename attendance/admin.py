from django.contrib import admin
from .models import Attendance

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'date', 'status', 'faculty')
    list_filter = ('status', 'date', 'subject__department')
    search_fields = ('student__roll_number', 'student__user__first_name', 'subject__name', 'subject__code')
