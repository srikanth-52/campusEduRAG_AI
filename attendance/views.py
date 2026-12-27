from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Attendance
from students.models import Student
from academics.models import Subject

@login_required
def attendance_overview(request):
    if request.user.is_student_role:
        return redirect('students:attendance')
    elif request.user.is_faculty_role:
        return redirect('faculty:attendance')
    return redirect('administration:dashboard')
