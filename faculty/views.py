import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from datetime import date
from accounts.decorators import faculty_required, hod_required
from accounts.models import User
from .models import Faculty
from academics.models import Subject, Timetable, Department
from students.models import Student
from attendance.models import Attendance
from examinations.models import Exam, Marks, MarksSubmissionBatch
from documents.models import CollegeDocument
from notices.models import Notice
from .forms import MaterialUploadForm, DepartmentStudentEnrollmentForm

@faculty_required
def dashboard_view(request):
    try:
        faculty = request.user.faculty_profile
    except Exception:
        messages.error(request, "Faculty profile not found. Please contact administrator.")
        return redirect('accounts:profile')

    assigned_subjects = faculty.assigned_subjects.all()
    total_subjects = assigned_subjects.count()
    
    # Students in the department
    department_students = Student.objects.filter(department=faculty.department)
    total_students = department_students.count()

    # Materials uploaded by this faculty
    materials_count = CollegeDocument.objects.filter(uploaded_by=request.user).count()

    # Today's timetable
    day_map = {0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 4: 'FRI', 5: 'SAT', 6: 'SUN'}
    today_code = day_map.get(timezone.now().weekday(), 'MON')
    today_classes = Timetable.objects.filter(
        faculty=faculty,
        day_of_week=today_code
    ).select_related('subject', 'department').order_by('start_time')

    # Recent Notices
    recent_notices = Notice.objects.filter(is_active=True).order_by('-is_pinned', '-created_at')[:5]

    context = {
        'faculty': faculty,
        'assigned_subjects': assigned_subjects,
        'total_subjects': total_subjects,
        'total_students': total_students,
        'materials_count': materials_count,
        'today_classes': today_classes,
        'recent_notices': recent_notices,
    }
    return render(request, 'faculty/dashboard.html', context)

@faculty_required
def students_view(request):
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    enroll_form = DepartmentStudentEnrollmentForm()

    if request.method == 'POST':
        enroll_form = DepartmentStudentEnrollmentForm(request.POST)
        if enroll_form.is_valid():
            user = User.objects.create_user(
                username=enroll_form.cleaned_data['username'],
                email=enroll_form.cleaned_data['email'],
                password=enroll_form.cleaned_data['password'],
                first_name=enroll_form.cleaned_data['first_name'],
                last_name=enroll_form.cleaned_data['last_name'],
                role='STUDENT'
            )
            st = enroll_form.save(commit=False)
            st.user = user
            st.department = faculty.department
            st.save()
            messages.success(request, f"Student '{st.roll_number}' ({st.display_name}) enrolled into {faculty.department.code} successfully.")
            return redirect('faculty:students')
        else:
            messages.error(request, "Please correct the errors in the student enrollment form.")

    sem = request.GET.get('sem')
    sec = request.GET.get('sec')
    query = request.GET.get('q')

    all_dept_students = Student.objects.filter(department=faculty.department).select_related('user').order_by('semester', 'roll_number')
    students = all_dept_students

    if sem:
        students = students.filter(semester=sem)
    if sec:
        students = students.filter(section=sec)
    if query:
        students = students.filter(
            Q(roll_number__icontains=query) |
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__email__icontains=query)
        )

    # Compute department stats
    total_dept_count = all_dept_students.count()
    low_attendance_count = sum(1 for s in all_dept_students if s.get_overall_attendance() < 75.0)

    context = {
        'faculty': faculty,
        'students': students,
        'selected_sem': sem,
        'selected_sec': sec,
        'query': query,
        'enroll_form': enroll_form,
        'total_dept_count': total_dept_count,
        'low_attendance_count': low_attendance_count,
    }
    return render(request, 'faculty/students.html', context)

@faculty_required
def attendance_view(request):
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    assigned_subjects = faculty.assigned_subjects.all()
    selected_subject_id = request.GET.get('subject') or (assigned_subjects.first().id if assigned_subjects.exists() else None)
    selected_date_str = request.GET.get('date', timezone.now().strftime('%Y-%m-%d'))
    
    selected_subject = None
    students = []
    attendance_records = {}

    if selected_subject_id:
        selected_subject = get_object_or_404(Subject, id=selected_subject_id)
        # Fetch students matching this subject's department & semester
        students = Student.objects.filter(
            department=selected_subject.department,
            semester=selected_subject.semester
        ).select_related('user').order_by('roll_number')

        # Existing records for this date
        try:
            query_date = timezone.datetime.strptime(selected_date_str, '%Y-%m-%d').date()
        except ValueError:
            query_date = timezone.now().date()
            selected_date_str = query_date.strftime('%Y-%m-%d')

        existing = Attendance.objects.filter(
            subject=selected_subject,
            date=query_date
        )
        for att in existing:
            attendance_records[att.student_id] = att.status

    if request.method == 'POST':
        subj_id = request.POST.get('subject_id')
        att_date_str = request.POST.get('attendance_date')
        try:
            att_date = timezone.datetime.strptime(att_date_str, '%Y-%m-%d').date()
        except Exception:
            att_date = timezone.now().date()

        subj = get_object_or_404(Subject, id=subj_id)
        target_students = Student.objects.filter(department=subj.department, semester=subj.semester)

        saved_count = 0
        for st in target_students:
            status_val = request.POST.get(f'status_{st.id}', 'PRESENT')
            Attendance.objects.update_or_create(
                student=st,
                subject=subj,
                date=att_date,
                defaults={
                    'faculty': faculty,
                    'status': status_val,
                }
            )
            saved_count += 1

        messages.success(request, f"Attendance saved successfully for {saved_count} students on {att_date}.")
        return redirect(f"{request.path}?subject={subj.id}&date={att_date_str}")

    context = {
        'faculty': faculty,
        'assigned_subjects': assigned_subjects,
        'selected_subject': selected_subject,
        'selected_date': selected_date_str,
        'students': students,
        'attendance_records': attendance_records,
    }
    return render(request, 'faculty/attendance.html', context)

@faculty_required
def marks_view(request):
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    assigned_subjects = faculty.assigned_subjects.all()
    # Faculty only enters internal assessment (Mid-Terms & Lab Practicals). End-Semester SEE exams are handled by Exam Branch.
    exams = Exam.objects.filter(exam_type__in=['MID_TERM_1', 'MID_TERM_2', 'LAB_PRACTICAL']).order_by('-academic_year', 'semester')
    
    selected_subject_id = request.GET.get('subject') or (assigned_subjects.first().id if assigned_subjects.exists() else None)
    selected_exam_id = request.GET.get('exam') or (exams.first().id if exams.exists() else None)

    selected_subject = None
    selected_exam = None
    batch = None
    students_data = []
    is_editable = True

    if selected_subject_id and selected_exam_id:
        selected_subject = get_object_or_404(Subject, id=selected_subject_id)
        selected_exam = get_object_or_404(Exam, id=selected_exam_id)

        # Enforce role restriction: Faculty cannot enter Semester End regular exams
        if selected_exam.exam_type == 'SEMESTER_END':
            messages.warning(request, "Semester End Regular (SEE) examination marks are entered and declared exclusively by the Examination Branch Centre.")
            return redirect('faculty:marks')

        # Retrieve submission batch tracker
        batch = MarksSubmissionBatch.objects.filter(
            subject=selected_subject,
            exam=selected_exam,
            faculty=faculty
        ).first()

        # Faculty can edit ONLY if batch is in DRAFT or RETURNED_BY_HOD state
        if batch and batch.status not in ('DRAFT', 'RETURNED_BY_HOD', 'RETURNED'):
            is_editable = False

        students = Student.objects.filter(
            department=selected_subject.department,
            semester=selected_subject.semester
        ).select_related('user').order_by('roll_number')

        for st in students:
            mark_entry = Marks.objects.filter(
                student=st,
                subject=selected_subject,
                exam=selected_exam
            ).first()
            students_data.append({
                'student': st,
                'marks': mark_entry,
            })

    if request.method == 'POST':
        subj_id = request.POST.get('subject_id')
        ex_id = request.POST.get('exam_id')
        action = request.POST.get('action', 'save_draft')  # 'save_draft' or 'submit_hod'

        subj = get_object_or_404(Subject, id=subj_id)
        ex = get_object_or_404(Exam, id=ex_id)

        # Security check: Block faculty from posting End-Semester marks
        if ex.exam_type == 'SEMESTER_END':
            messages.error(request, "Access Denied: End-Semester Regular examination marks are strictly managed and declared by the Examination Branch Centre.")
            return redirect('faculty:marks')

        # Check locking: if already submitted to HOD or forwarded, prevent faculty edit
        existing_batch = MarksSubmissionBatch.objects.filter(subject=subj, exam=ex, faculty=faculty).first()
        if existing_batch and existing_batch.status not in ('DRAFT', 'RETURNED_BY_HOD', 'RETURNED'):
            messages.error(request, f"Marks for {subj.code} are locked at stage: {existing_batch.get_status_display()}. Modifications are not permitted.")
            return redirect(f"{request.path}?subject={subj.id}&exam={ex.id}")

        if action in ('submit_hod', 'submit_admin'):
            new_status = 'SUBMITTED_TO_HOD'
            submitted_to_hod_at = timezone.now()
            is_locked_val = True
            is_posted_val = False
            action_msg = f"Internal marks for {subj.code} ({ex.name}) submitted to Head of Department (HOD) for verification."
        else:
            new_status = 'DRAFT'
            submitted_to_hod_at = None
            is_locked_val = False
            is_posted_val = False
            action_msg = f"Internal marks draft saved successfully for {subj.code} ({ex.name}). Click 'Submit to HOD' when ready."

        batch, _ = MarksSubmissionBatch.objects.update_or_create(
            subject=subj,
            exam=ex,
            faculty=faculty,
            defaults={
                'status': new_status,
                'is_locked': is_locked_val,
                'submitted_at': timezone.now() if action in ('submit_hod', 'submit_admin') else None,
                'submitted_to_hod_at': submitted_to_hod_at if action in ('submit_hod', 'submit_admin') else (batch.submitted_to_hod_at if batch else None),
            }
        )

        target_students = Student.objects.filter(department=subj.department, semester=subj.semester)
        for st in target_students:
            internal_str = request.POST.get(f'internal_{st.id}', '')
            
            try:
                internal = float(internal_str) if internal_str != '' else 0.0
            except ValueError:
                internal = 0.0
                
            # Faculty only submits internal marks (external is 0.0)
            external = 0.0
            total = internal
            grade = Marks.calculate_grade(total)
            is_passed = True

            Marks.objects.update_or_create(
                student=st,
                subject=subj,
                exam=ex,
                defaults={
                    'batch': batch,
                    'internal_marks': internal,
                    'external_marks': external,
                    'total_marks': total,
                    'grade': grade,
                    'is_passed': is_passed,
                    'verification_status': new_status,
                    'is_posted': is_posted_val,
                    'is_locked': is_locked_val,
                    'submitted_by_faculty': faculty,
                }
            )

        messages.success(request, action_msg)
        return redirect(f"{request.path}?subject={subj.id}&exam={ex.id}")

    context = {
        'faculty': faculty,
        'assigned_subjects': assigned_subjects,
        'exams': exams,
        'selected_subject': selected_subject,
        'selected_exam': selected_exam,
        'batch': batch,
        'students_data': students_data,
        'is_editable': is_editable,
    }
    return render(request, 'faculty/marks.html', context)

@faculty_required
def download_marks_template_view(request, subject_id, exam_id):
    """Generate and download a CSV roster template with student roll numbers for bulk mid marks upload."""
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    subject = get_object_or_404(Subject, id=subject_id)
    exam = get_object_or_404(Exam, id=exam_id)

    response = HttpResponse(content_type='text/csv')
    safe_exam_name = exam.name.replace(' ', '_').replace('/', '_')
    filename = f"{subject.code}_{safe_exam_name}_Mid_Marks_Template.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(['roll_number', 'student_name', f'internal_marks_max_{exam.max_internal_marks}'])

    students = Student.objects.filter(
        department=subject.department,
        semester=subject.semester
    ).select_related('user').order_by('roll_number')

    for st in students:
        mark = Marks.objects.filter(student=st, subject=subject, exam=exam).first()
        current_marks = mark.internal_marks if mark and mark.internal_marks is not None else ''
        writer.writerow([st.roll_number, st.display_name, current_marks])

    return response

@faculty_required
def upload_mid_marks_csv_view(request):
    """Bulk upload and parse Continuous Internal Assessment (Mid / Lab) marks via CSV file."""
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    if request.method != 'POST':
        return redirect('faculty:marks')

    subject_id = request.POST.get('subject_id')
    exam_id = request.POST.get('exam_id')
    action = request.POST.get('action', 'save_draft')  # 'save_draft' or 'submit_hod'
    csv_file = request.FILES.get('csv_file')

    if not subject_id or not exam_id or not csv_file:
        messages.error(request, "Please select course, examination, and upload a valid CSV file.")
        return redirect('faculty:marks')

    subject = get_object_or_404(Subject, id=subject_id)
    exam = get_object_or_404(Exam, id=exam_id)

    if exam.exam_type == 'SEMESTER_END':
        messages.error(request, "Access Denied: End-Semester exam marks cannot be uploaded by Faculty.")
        return redirect('faculty:marks')

    # Enforce locking: cannot upload if batch is already in review or approved
    existing_batch = MarksSubmissionBatch.objects.filter(subject=subject, exam=exam, faculty=faculty).first()
    if existing_batch and existing_batch.status not in ('DRAFT', 'RETURNED_BY_HOD', 'RETURNED'):
        messages.error(request, f"Marks for {subject.code} are locked ({existing_batch.get_status_display()}). Cannot overwrite with CSV.")
        return redirect(f"{reverse('faculty:marks')}?subject={subject.id}&exam={exam.id}")

    if not csv_file.name.lower().endswith(('.csv', '.txt')):
        messages.error(request, "Invalid file format. Please upload a standard CSV (.csv) file.")
        return redirect(f"{reverse('faculty:marks')}?subject={subject.id}&exam={exam.id}")

    try:
        decoded_file = csv_file.read().decode('utf-8-sig').splitlines()
        reader = csv.reader(decoded_file)
        rows = list(reader)
        if not rows:
            messages.error(request, "Uploaded CSV file is empty.")
            return redirect(f"{reverse('faculty:marks')}?subject={subject.id}&exam={exam.id}")

        # Determine column indexes
        header = [col.strip().lower() for col in rows[0]]
        roll_idx = None
        marks_idx = None

        for idx, col in enumerate(header):
            if any(k in col for k in ['roll', 'roll_number', 'roll_no', 'htno', 'student_id']):
                roll_idx = idx
            elif any(k in col for k in ['mark', 'internal', 'score', 'mid']):
                marks_idx = idx

        start_row = 1
        if roll_idx is None or marks_idx is None:
            # Fallback heuristic: col 0 = roll, col 2 (or 1) = marks
            roll_idx = 0
            marks_idx = 2 if len(rows[0]) > 2 else 1
            start_row = 1

        if action in ('submit_hod', 'submit_admin'):
            new_status = 'SUBMITTED_TO_HOD'
            submitted_to_hod_at = timezone.now()
            is_locked_val = True
            is_posted_val = False
            action_msg_suffix = "and submitted to HOD for departmental verification."
        else:
            new_status = 'DRAFT'
            submitted_to_hod_at = None
            is_locked_val = False
            is_posted_val = False
            action_msg_suffix = "as draft. You can review and click 'Submit to HOD' when ready."

        batch, _ = MarksSubmissionBatch.objects.update_or_create(
            subject=subject,
            exam=exam,
            faculty=faculty,
            defaults={
                'status': new_status,
                'is_locked': is_locked_val,
                'submitted_at': timezone.now() if action in ('submit_hod', 'submit_admin') else None,
                'submitted_to_hod_at': submitted_to_hod_at if action in ('submit_hod', 'submit_admin') else (existing_batch.submitted_to_hod_at if existing_batch else None),
            }
        )

        students_map = {
            s.roll_number.strip().upper(): s
            for s in Student.objects.filter(department=subject.department, semester=subject.semester)
        }

        updated_count = 0
        skipped_count = 0
        error_rows = []

        for row_num, row in enumerate(rows[start_row:], start=start_row + 1):
            if not row or not any(row):
                continue
            if len(row) <= roll_idx:
                continue

            roll = str(row[roll_idx]).strip().upper()
            if not roll:
                continue

            student = students_map.get(roll)
            if not student:
                skipped_count += 1
                continue

            marks_val_str = str(row[marks_idx]).strip() if len(row) > marks_idx else ''
            if marks_val_str == '':
                internal_score = 0.0
            else:
                try:
                    internal_score = float(marks_val_str)
                except ValueError:
                    error_rows.append(f"Row {row_num} ({roll}): invalid marks '{marks_val_str}'")
                    continue

            # Bounds check
            if internal_score < 0:
                internal_score = 0.0
            elif internal_score > exam.max_internal_marks:
                error_rows.append(f"Row {row_num} ({roll}): marks {internal_score} exceeds max limit of {exam.max_internal_marks}")
                continue

            total = internal_score
            grade = Marks.calculate_grade(total)

            Marks.objects.update_or_create(
                student=student,
                subject=subject,
                exam=exam,
                defaults={
                    'batch': batch,
                    'internal_marks': internal_score,
                    'external_marks': 0.0,
                    'total_marks': total,
                    'grade': grade,
                    'is_passed': True,
                    'verification_status': new_status,
                    'is_posted': is_posted_val,
                    'is_locked': is_locked_val,
                    'submitted_by_faculty': faculty,
                }
            )
            updated_count += 1

        if error_rows:
            messages.warning(request, f"Uploaded {updated_count} student marks with some warnings: " + "; ".join(error_rows[:5]))
        else:
            messages.success(request, f"Successfully uploaded CSV internal marks for {updated_count} students {action_msg_suffix}")

        if skipped_count > 0:
            messages.info(request, f"Note: {skipped_count} entries in CSV did not match enrolled students in {subject.code} (Sem {subject.semester}).")

    except Exception as e:
        messages.error(request, f"Error processing CSV file: {str(e)}")

    return redirect(f"{reverse('faculty:marks')}?subject={subject.id}&exam={exam.id}")

# ==========================================
# HOD DEPARTMENT MARKS REVIEW & APPROVAL PORTAL
# ==========================================

@hod_required
def hod_marks_review_list_view(request):
    """HOD Portal: List and manage all departmental faculty marks submissions."""
    user = request.user
    dept = None
    if hasattr(user, 'faculty_profile') and user.faculty_profile.department:
        dept = user.faculty_profile.department
    elif user.is_superuser:
        dept = Department.objects.first()

    if not dept:
        messages.error(request, "No department associated with this HOD account.")
        return redirect('faculty:dashboard')

    batches_qs = MarksSubmissionBatch.objects.filter(
        subject__department=dept
    ).select_related('subject', 'exam', 'faculty__user', 'hod_reviewer').order_by('-submitted_to_hod_at', '-created_at')

    status_filter = request.GET.get('status')
    if status_filter:
        batches = batches_qs.filter(status=status_filter)
    else:
        batches = batches_qs

    pending_count = batches_qs.filter(status__in=['SUBMITTED_TO_HOD', 'SUBMITTED']).count()
    approved_count = batches_qs.filter(status__in=['APPROVED_BY_HOD', 'SUBMITTED_TO_ADMIN', 'APPROVED_AND_PUBLISHED', 'VERIFIED_AND_POSTED']).count()
    returned_count = batches_qs.filter(status__in=['RETURNED_BY_HOD', 'RETURNED']).count()

    context = {
        'department': dept,
        'batches': batches,
        'selected_status': status_filter,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'returned_count': returned_count,
    }
    return render(request, 'faculty/hod_marks_review.html', context)

@hod_required
def hod_marks_review_detail_view(request, batch_id):
    """HOD Portal: Review student mark entries for a specific batch, approve & forward to Exam Branch, or return to Faculty."""
    user = request.user
    batch = get_object_or_404(
        MarksSubmissionBatch.objects.select_related('subject__department', 'exam', 'faculty__user'),
        id=batch_id
    )
    
    # Department verification
    if not user.is_superuser and hasattr(user, 'faculty_profile'):
        if batch.subject.department != user.faculty_profile.department:
            messages.error(request, "You can only review marks for your own department.")
            return redirect('faculty:hod_marks_review_list')

    marks_records = Marks.objects.filter(
        subject=batch.subject,
        exam=batch.exam
    ).select_related('student__user', 'student__department').order_by('student__roll_number')

    if request.method == 'POST':
        action = request.POST.get('action')  # 'approve_and_forward' or 'return_to_faculty'
        hod_remarks = request.POST.get('hod_remarks', '').strip()

        if action == 'approve_and_forward':
            # Allow HOD to tweak internal marks if required
            for m in marks_records:
                int_str = request.POST.get(f'internal_{m.student.id}', '')
                if int_str != '':
                    try:
                        m.internal_marks = float(int_str)
                        m.total_marks = m.internal_marks
                        m.grade = Marks.calculate_grade(m.total_marks)
                    except ValueError:
                        pass
                m.verification_status = 'APPROVED_BY_HOD'
                m.approved_by_hod = user
                m.save()

            batch.status = 'APPROVED_BY_HOD'
            batch.hod_reviewer = user
            batch.hod_reviewed_at = timezone.now()
            batch.hod_remarks = hod_remarks or "Verified and Approved by HOD. Forwarded to Exam Branch."
            batch.is_locked = True
            batch.save()

            messages.success(request, f"Internal marks for {batch.subject.code} ({batch.exam.name}) APPROVED by HOD and successfully FORWARDED to Examination Branch.")
            return redirect('faculty:hod_marks_review_list')

        elif action == 'return_to_faculty':
            if not hod_remarks:
                hod_remarks = "Please re-verify student internal marks and resubmit to HOD."

            batch.status = 'RETURNED_BY_HOD'
            batch.hod_reviewer = user
            batch.hod_reviewed_at = timezone.now()
            batch.hod_remarks = hod_remarks
            batch.is_locked = False  # Unlock for faculty correction
            batch.save()

            marks_records.update(
                verification_status='RETURNED_BY_HOD',
                is_locked=False
            )

            messages.warning(request, f"Marks submission for {batch.subject.code} RETURNED to {batch.faculty.display_name} for correction.")
            return redirect('faculty:hod_marks_review_list')

    context = {
        'batch': batch,
        'marks_records': marks_records,
    }
    return render(request, 'faculty/hod_marks_detail.html', context)

@faculty_required
def materials_view(request):
    faculty = getattr(request.user, 'faculty_profile', None)
    if not faculty:
        return redirect('accounts:profile')

    if request.method == 'POST':
        form = MaterialUploadForm(request.POST, request.FILES, faculty=faculty)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.department = faculty.department
            doc.save()

            # Trigger RAG Indexing
            try:
                from documents.document_processor import process_and_index_document
                process_and_index_document(doc)
                messages.success(request, f"Document '{doc.title}' uploaded and indexed into RAG AI Knowledge Base!")
            except Exception as e:
                messages.warning(request, f"Document uploaded, but RAG indexing notice: {e}")

            return redirect('faculty:materials')
    else:
        form = MaterialUploadForm(faculty=faculty)

    my_materials = CollegeDocument.objects.filter(uploaded_by=request.user).order_by('-uploaded_at')
    department_materials = CollegeDocument.objects.filter(department=faculty.department).exclude(uploaded_by=request.user).order_by('-uploaded_at')

    context = {
        'faculty': faculty,
        'form': form,
        'my_materials': my_materials,
        'department_materials': department_materials,
    }
    return render(request, 'faculty/materials.html', context)
