from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.decorators import student_required
from .models import Student
from academics.models import Subject, Timetable, Department
from attendance.models import Attendance
from examinations.models import Exam, Marks
from documents.models import CollegeDocument
from notices.models import Notice

@student_required
def dashboard_view(request):
    try:
        student = request.user.student_profile
    except Exception:
        messages.error(request, "Student profile not found. Please contact administration.")
        return redirect('accounts:profile')

    # Current semester subjects
    subjects = Subject.objects.filter(
        department=student.department,
        semester=student.semester
    )

    # Attendance Stats
    overall_attendance = student.get_overall_attendance()

    # Today's timetable
    day_map = {0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 4: 'FRI', 5: 'SAT', 6: 'SUN'}
    today_code = day_map.get(timezone.now().weekday(), 'MON')
    today_classes = Timetable.objects.filter(
        department=student.department,
        semester=student.semester,
        section=student.section,
        day_of_week=today_code
    ).select_related('subject', 'faculty__user').order_by('start_time')

    # Recent Notices
    recent_notices = Notice.objects.filter(is_active=True).order_by('-is_pinned', '-created_at')[:4]

    # Quick count of study materials
    materials_count = CollegeDocument.objects.filter(
        department=student.department
    ).count()

    context = {
        'student': student,
        'subjects': subjects,
        'overall_attendance': overall_attendance,
        'today_classes': today_classes,
        'recent_notices': recent_notices,
        'materials_count': materials_count,
    }
    return render(request, 'students/dashboard.html', context)

@student_required
def profile_view(request):
    student = get_object_or_404(Student, user=request.user)
    return render(request, 'students/profile.html', {'student': student})

@student_required
def attendance_view(request):
    student = get_object_or_404(Student, user=request.user)
    subjects = Subject.objects.filter(department=student.department, semester=student.semester)

    subject_stats = []
    total_classes = 0
    total_attended = 0

    for subj in subjects:
        data = student.get_subject_attendance(subj)
        total_classes += data['total']
        total_attended += data['present']
        
        # Recent logs for this subject
        logs = Attendance.objects.filter(
            student=student, 
            subject=subj
        ).order_by('-date')[:5]

        subject_stats.append({
            'subject': subj,
            'total': data['total'],
            'present': data['present'],
            'absent': data['total'] - data['present'],
            'percentage': data['percentage'],
            'is_shortage': data['percentage'] < 75.0,
            'recent_logs': logs,
        })

    overall_percentage = round((total_attended / total_classes * 100), 1) if total_classes > 0 else 100.0

    context = {
        'student': student,
        'subject_stats': subject_stats,
        'total_classes': total_classes,
        'total_attended': total_attended,
        'overall_percentage': overall_percentage,
    }
    return render(request, 'students/attendance.html', context)

@student_required
def marks_view(request):
    student = get_object_or_404(Student, user=request.user)
    
    # Group marks by exam (only exams that are published by Admin)
    exams = Exam.objects.filter(is_published=True).order_by('-academic_year', 'semester')
    exam_results = []

    for ex in exams:
        marks_list = Marks.objects.filter(
            student=student,
            exam=ex,
            is_posted=True
        ).select_related('subject', 'submitted_by_faculty', 'verified_by_admin')

        if marks_list.exists():
            total_obtained = sum(m.total_marks for m in marks_list)
            max_possible = marks_list.count() * 100
            percentage = round((total_obtained / max_possible) * 100, 2) if max_possible > 0 else 0
            
            total_credits = sum(m.subject.credits for m in marks_list)
            total_grade_points = sum(m.subject.credits * m.grade_point for m in marks_list)
            sgpa = round(total_grade_points / total_credits, 2) if total_credits > 0 else round(percentage / 9.5, 2)
            
            exam_results.append({
                'exam': ex,
                'marks_list': marks_list,
                'total_obtained': total_obtained,
                'max_possible': max_possible,
                'percentage': percentage,
                'sgpa': sgpa,
            })

    context = {
        'student': student,
        'exam_results': exam_results,
    }
    return render(request, 'students/marks.html', context)

@student_required
def results_view(request):
    """Official Semester Examination Results declared by College Administration and Examination Branch."""
    student = get_object_or_404(Student.objects.select_related('department', 'user'), user=request.user)
    
    # Only show exams officially declared and published by College Admin
    published_exams = Exam.objects.filter(is_published=True).order_by('-academic_year', '-semester', '-created_at')
    
    selected_exam_id = request.GET.get('exam')
    selected_exam = None
    if selected_exam_id:
        selected_exam = published_exams.filter(id=selected_exam_id).first()
    
    if not selected_exam and published_exams.exists():
        selected_exam = published_exams.first()

    declared_results = []
    
    for ex in published_exams:
        marks_list = Marks.objects.filter(
            student=student,
            exam=ex,
            is_posted=True,
            verification_status__in=['APPROVED_AND_PUBLISHED', 'VERIFIED_AND_POSTED']
        ).select_related('subject', 'submitted_by_faculty', 'verified_by_admin', 'approved_by_hod')

        if marks_list.exists():
            total_credits = sum(m.subject.credits for m in marks_list)
            earned_credits = sum(m.subject.credits for m in marks_list if m.is_passed)
            total_grade_points = sum(m.subject.credits * m.grade_point for m in marks_list)
            sgpa = round(total_grade_points / total_credits, 2) if total_credits > 0 else 0.0
            has_backlog = any(not m.is_passed for m in marks_list)
            result_status = 'BACKLOG' if has_backlog else 'PASSED'
            
            declared_results.append({
                'exam': ex,
                'marks_list': marks_list,
                'total_credits': total_credits,
                'earned_credits': earned_credits,
                'sgpa': sgpa,
                'result_status': result_status,
                'has_backlog': has_backlog,
                'is_selected': (selected_exam and ex.id == selected_exam.id),
            })

    active_result = next((r for r in declared_results if selected_exam and r['exam'].id == selected_exam.id), None)
    if not active_result and declared_results:
        active_result = declared_results[0]

    context = {
        'student': student,
        'declared_results': declared_results,
        'active_result': active_result,
        'published_exams': published_exams,
        'selected_exam': selected_exam,
    }
    return render(request, 'students/results.html', context)

@student_required
def timetable_view(request):
    student = get_object_or_404(Student, user=request.user)
    
    days = [
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
        ('SAT', 'Saturday'),
    ]

    day_map = {0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 4: 'FRI', 5: 'SAT', 6: 'SUN'}
    today_code = day_map.get(timezone.now().weekday(), 'MON')

    schedule = {}
    for code, label in days:
        classes = Timetable.objects.filter(
            department=student.department,
            semester=student.semester,
            section=student.section,
            day_of_week=code
        ).select_related('subject', 'faculty__user').order_by('start_time')
        schedule[label] = {
            'code': code,
            'is_today': (code == today_code),
            'classes': classes
        }

    context = {
        'student': student,
        'schedule': schedule,
    }
    return render(request, 'students/timetable.html', context)

@student_required
def materials_view(request):
    student = get_object_or_404(Student, user=request.user)
    subj_filter = request.GET.get('subject')

    materials = CollegeDocument.objects.filter(
        department=student.department
    ).select_related('subject', 'uploaded_by').order_by('-uploaded_at')

    if subj_filter:
        materials = materials.filter(subject_id=subj_filter)

    subjects = Subject.objects.filter(department=student.department, semester=student.semester)

    context = {
        'student': student,
        'materials': materials,
        'subjects': subjects,
        'selected_subj': subj_filter,
    }
    return render(request, 'students/materials.html', context)
