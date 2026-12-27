from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Exam, Marks

@login_required
def exam_results_overview(request):
    if request.user.is_student_role:
        return redirect('students:marks')
    elif request.user.is_faculty_role:
        return redirect('faculty:marks')
    return redirect('administration:dashboard')
