from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Department, Subject, Timetable

@login_required
def subject_list_view(request):
    dept_id = request.GET.get('dept')
    sem = request.GET.get('sem')
    
    subjects = Subject.objects.select_related('department').all()
    if dept_id:
        subjects = subjects.filter(department_id=dept_id)
    if sem:
        subjects = subjects.filter(semester=sem)
        
    departments = Department.objects.all()
    return render(request, 'academics/subjects.html', {
        'subjects': subjects,
        'departments': departments,
        'selected_dept': dept_id,
        'selected_sem': sem,
    })
