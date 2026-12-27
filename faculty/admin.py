from django.contrib import admin
from .models import Faculty

@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'display_name', 'department', 'designation', 'qualification')
    list_filter = ('department', 'designation')
    search_fields = ('employee_id', 'user__username', 'user__first_name', 'user__last_name')
    filter_horizontal = ('assigned_subjects',)
