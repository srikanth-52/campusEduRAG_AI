from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from accounts.decorators import admin_required
from accounts.models import User
from academics.models import Department, Course, Subject
from faculty.models import Faculty
from students.models import Student
from documents.models import CollegeDocument
from notices.models import Notice
from chatbot.models import ChatHistory
from rag.vector_store import get_vector_store
from documents.document_processor import process_and_index_document
from examinations.models import Exam, Marks, MarksSubmissionBatch
from django.utils import timezone
import csv
import io
from django.http import HttpResponse
from .forms import (
    DepartmentForm, 
    DocumentUploadAdminForm, 
    NoticeCreationForm,
    FacultyCreationForm,
    StudentCreationForm,
    FacultyCSVUploadForm,
    StudentCSVUploadForm,
    FacultyEditForm,
    StudentEditForm
)

@admin_required
def dashboard_view(request):
    """Main College Administration Dashboard with system telemetry and analytics."""
    total_departments = Department.objects.count()
    total_faculty = Faculty.objects.count()
    total_students = Student.objects.count()
    total_documents = CollegeDocument.objects.count()
    indexed_documents = CollegeDocument.objects.filter(is_indexed_in_rag=True).count()

    # Vector store telemetry
    vector_store = get_vector_store()
    rag_stats = vector_store.get_stats()

    # Recent queries logged in AI Chatbot
    recent_queries = ChatHistory.objects.select_related('user').order_by('-created_at')[:8]

    # Recent Notices
    recent_notices = Notice.objects.all().order_by('-created_at')[:5]

    # Department breakdown
    departments = Department.objects.all()

    context = {
        'total_departments': total_departments,
        'total_faculty': total_faculty,
        'total_students': total_students,
        'total_documents': total_documents,
        'indexed_documents': indexed_documents,
        'rag_stats': rag_stats,
        'recent_queries': recent_queries,
        'recent_notices': recent_notices,
        'departments': departments,
    }
    return render(request, 'administration/dashboard.html', context)

@admin_required
def departments_view(request):
    departments = Department.objects.all()
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Department created successfully.")
            return redirect('administration:departments')
    else:
        form = DepartmentForm()

    return render(request, 'administration/departments.html', {
        'departments': departments,
        'form': form
    })

@admin_required
def faculty_list_view(request):
    faculty_list = Faculty.objects.select_related('user', 'department').all()
    csv_form = FacultyCSVUploadForm()
    
    if request.method == 'POST':
        form = FacultyCreationForm(request.POST)
        if form.is_valid():
            # Create User first
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                role='HOD' if form.cleaned_data['designation'] == 'HOD' else 'FACULTY'
            )
            fac = form.save(commit=False)
            fac.user = user
            fac.save()
            form.save_m2m()  # for assigned subjects
            messages.success(request, f"Faculty account '{user.username}' created successfully.")
            return redirect('administration:faculty_list')
        else:
            messages.error(request, "Please correct the errors in the faculty registration form.")
    else:
        form = FacultyCreationForm()

    departments = Department.objects.all()

    return render(request, 'administration/faculty_list.html', {
        'faculty_list': faculty_list,
        'form': form,
        'csv_form': csv_form,
        'departments': departments,
    })

@admin_required
def faculty_bulk_upload_view(request):
    """Bulk import faculty members via CSV file."""
    if request.method == 'POST':
        form = FacultyCSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            try:
                decoded_file = csv_file.read().decode('utf-8-sig', errors='ignore')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                
                success_count = 0
                errors = []
                
                for row_idx, row in enumerate(reader, start=2):
                    first_name = row.get('first_name', '').strip()
                    last_name = row.get('last_name', '').strip()
                    username = row.get('username', '').strip()
                    email = row.get('email', '').strip()
                    employee_id = row.get('employee_id', '').strip()
                    dept_code = row.get('department_code', '').strip().upper()
                    designation = row.get('designation', 'ASST_PROF').strip().upper()
                    qualification = row.get('qualification', 'M.Tech, Ph.D').strip()
                    specialization = row.get('specialization', '').strip()
                    password = row.get('password', 'faculty123').strip() or 'faculty123'

                    if not username or not employee_id or not dept_code:
                        errors.append(f"Row {row_idx}: Missing required fields (username, employee_id, or department_code).")
                        continue

                    if User.objects.filter(username__iexact=username).exists():
                        errors.append(f"Row {row_idx}: Username '{username}' already exists.")
                        continue

                    if Faculty.objects.filter(employee_id__iexact=employee_id).exists():
                        errors.append(f"Row {row_idx}: Faculty Employee ID '{employee_id}' already exists.")
                        continue

                    dept = Department.objects.filter(code__iexact=dept_code).first()
                    if not dept:
                        errors.append(f"Row {row_idx}: Department with code '{dept_code}' does not exist.")
                        continue

                    role = 'HOD' if designation == 'HOD' else 'FACULTY'
                    user = User.objects.create_user(
                        username=username,
                        email=email or f"{username}@campus.edu",
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                        role=role
                    )
                    Faculty.objects.create(
                        user=user,
                        employee_id=employee_id,
                        department=dept,
                        designation=designation if designation in ('HOD', 'PROFESSOR', 'ASSOC_PROF', 'ASST_PROF', 'LECTURER') else 'ASST_PROF',
                        qualification=qualification,
                        specialization=specialization
                    )
                    success_count += 1

                if success_count > 0:
                    messages.success(request, f"Successfully imported {success_count} faculty members.")
                if errors:
                    messages.warning(request, f"Imported with {len(errors)} issues:\n" + " | ".join(errors[:5]))

            except Exception as e:
                messages.error(request, f"Failed to process CSV file: {e}")
        else:
            messages.error(request, "Invalid CSV file submission.")

    return redirect('administration:faculty_list')

@admin_required
def faculty_csv_template_view(request):
    """Download pre-formatted sample CSV template for faculty import."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="faculty_import_template.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'first_name', 'last_name', 'username', 'email', 'employee_id', 
        'department_code', 'designation', 'qualification', 'specialization', 'password'
    ])
    writer.writerow([
        'Dr. Ramesh', 'Gupta', 'prof_ramesh', 'ramesh.g@campus.edu', 'FAC_CSE_10', 
        'CSE', 'ASSOC_PROF', 'Ph.D in AI & Robotics', 'Artificial Intelligence, Deep Learning', 'faculty123'
    ])
    writer.writerow([
        'Priya', 'Sharma', 'prof_priya', 'priya.s@campus.edu', 'FAC_ECE_05', 
        'ECE', 'ASST_PROF', 'M.Tech in VLSI', 'Embedded Systems & IoT', 'faculty123'
    ])
    return response

@admin_required
def student_list_view(request):
    students = Student.objects.select_related('user', 'department').all()
    dept_filter = request.GET.get('dept')
    sem_filter = request.GET.get('sem')
    csv_form = StudentCSVUploadForm()

    if dept_filter:
        students = students.filter(department_id=dept_filter)
    if sem_filter:
        students = students.filter(semester=sem_filter)

    if request.method == 'POST':
        form = StudentCreationForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                role='STUDENT'
            )
            st = form.save(commit=False)
            st.user = user
            st.save()
            messages.success(request, f"Student account '{st.roll_number}' ({st.display_name}) created successfully.")
            return redirect('administration:student_list')
        else:
            messages.error(request, "Please correct the errors in the student enrollment form.")
    else:
        form = StudentCreationForm()

    departments = Department.objects.all()

    return render(request, 'administration/student_list.html', {
        'students': students,
        'form': form,
        'csv_form': csv_form,
        'departments': departments,
        'selected_dept': dept_filter,
        'selected_sem': sem_filter,
    })

@admin_required
def student_bulk_upload_view(request):
    """Bulk import students via CSV file."""
    if request.method == 'POST':
        form = StudentCSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            try:
                decoded_file = csv_file.read().decode('utf-8-sig', errors='ignore')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                
                success_count = 0
                errors = []
                
                for row_idx, row in enumerate(reader, start=2):
                    first_name = row.get('first_name', '').strip()
                    last_name = row.get('last_name', '').strip()
                    roll_number = row.get('roll_number', '').strip().upper()
                    email = row.get('email', '').strip()
                    dept_code = row.get('department_code', '').strip().upper()
                    year_val = row.get('year', '1').strip()
                    sem_val = row.get('semester', '1').strip()
                    section = row.get('section', 'A').strip().upper() or 'A'
                    batch_year = row.get('batch_year', '2023-2027').strip() or '2023-2027'
                    cgpa_val = row.get('cgpa', '8.0').strip()
                    password = row.get('password', 'student123').strip() or 'student123'
                    username = row.get('username', '').strip() or roll_number.lower()

                    if not roll_number or not dept_code:
                        errors.append(f"Row {row_idx}: Missing roll_number or department_code.")
                        continue

                    if Student.objects.filter(roll_number__iexact=roll_number).exists():
                        errors.append(f"Row {row_idx}: Student with Roll No '{roll_number}' already exists.")
                        continue

                    if User.objects.filter(username__iexact=username).exists():
                        errors.append(f"Row {row_idx}: Username '{username}' already exists.")
                        continue

                    dept = Department.objects.filter(code__iexact=dept_code).first()
                    if not dept:
                        errors.append(f"Row {row_idx}: Department '{dept_code}' not found.")
                        continue

                    try:
                        year = int(year_val)
                    except ValueError:
                        year = 1
                    try:
                        semester = int(sem_val)
                    except ValueError:
                        semester = 1
                    try:
                        cgpa = float(cgpa_val)
                    except ValueError:
                        cgpa = 8.0

                    user = User.objects.create_user(
                        username=username,
                        email=email or f"{roll_number.lower()}@campus.edu",
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                        role='STUDENT'
                    )
                    Student.objects.create(
                        user=user,
                        roll_number=roll_number,
                        department=dept,
                        year=year,
                        semester=semester,
                        section=section,
                        batch_year=batch_year,
                        cgpa=cgpa
                    )
                    success_count += 1

                if success_count > 0:
                    messages.success(request, f"Successfully enrolled {success_count} students.")
                if errors:
                    messages.warning(request, f"Imported with {len(errors)} issues:\n" + " | ".join(errors[:5]))

            except Exception as e:
                messages.error(request, f"Failed to process CSV file: {e}")
        else:
            messages.error(request, "Invalid CSV file submission.")

    return redirect('administration:student_list')

@admin_required
def student_csv_template_view(request):
    """Download pre-formatted sample CSV template for student enrollment."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="student_enrollment_template.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'first_name', 'last_name', 'roll_number', 'email', 'department_code', 
        'year', 'semester', 'section', 'batch_year', 'cgpa', 'password'
    ])
    writer.writerow([
        'Vikram', 'Aditya', '23CS005', 'vikram.23cs@campus.edu', 'CSE', 
        '2', '3', 'A', '2023-2027', '8.7', 'student123'
    ])
    writer.writerow([
        'Sneha', 'Patel', '23EC002', 'sneha.23ec@campus.edu', 'ECE', 
        '2', '3', 'A', '2023-2027', '9.1', 'student123'
    ])
    return response

@admin_required
def documents_management_view(request):
    documents = CollegeDocument.objects.select_related('department', 'subject', 'uploaded_by').all()
    
    if request.method == 'POST':
        form = DocumentUploadAdminForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.save()

            # Process and index immediately into RAG
            try:
                chunk_count = process_and_index_document(doc)
                messages.success(request, f"Document '{doc.title}' uploaded and indexed into RAG ({chunk_count} chunks)!")
            except Exception as e:
                messages.warning(request, f"Document saved, but indexing failed: {e}")

            return redirect('administration:documents')
    else:
        form = DocumentUploadAdminForm()

    return render(request, 'administration/documents.html', {
        'documents': documents,
        'form': form,
    })

@admin_required
def notices_management_view(request):
    notices = Notice.objects.all().order_by('-created_at')
    if request.method == 'POST':
        form = NoticeCreationForm(request.POST, request.FILES)
        if form.is_valid():
            ntc = form.save(commit=False)
            ntc.posted_by = request.user
            ntc.save()
            messages.success(request, "Notice published successfully.")
            return redirect('administration:notices')
    else:
        form = NoticeCreationForm()

    return render(request, 'administration/notices.html', {
        'notices': notices,
        'form': form,
    })

@admin_required
def reindex_all_view(request):
    """Reindexes all uploaded documents into the persistent PostgreSQL RAG store."""
    from rag.models import RAGChunk

    docs = CollegeDocument.objects.all()

    total_indexed = 0
    total_chunks = 0
    errors = []

    # Clear persistent RAG chunks and refresh in-memory vector store
    RAGChunk.objects.all().delete()
    vs = get_vector_store()
    vs.load()

    for doc in docs:
        try:
            chunks = process_and_index_document(doc)
            if chunks > 0:
                total_indexed += 1
                total_chunks += chunks
        except Exception as e:
            errors.append(f"Document {doc.id}: {e}")
            print(f"Reindex error: {e}")

    if errors:
        messages.warning(
            request,
            f"Indexed {total_indexed} documents with {total_chunks} chunks. "
            f"{len(errors)} documents failed."
        )
    else:
        messages.success(
            request,
            f"Successfully indexed {total_indexed} documents "
            f"with {total_chunks} chunks."
        )

    return redirect('administration:dashboard')


@admin_required
def query_logs_view(request):
    queries = ChatHistory.objects.select_related('user').all().order_by('-created_at')
    return render(request, 'administration/query_logs.html', {'queries': queries})

@admin_required
def edit_faculty_view(request, faculty_id):
    """Admin exclusive: Edit faculty details and assigned subjects."""
    faculty = get_object_or_404(Faculty.objects.select_related('user', 'department'), id=faculty_id)
    
    if request.method == 'POST':
        form = FacultyEditForm(request.POST, instance=faculty)
        if form.is_valid():
            fac = form.save(commit=False)
            # Update associated user
            user = fac.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.phone_number = form.cleaned_data.get('phone_number', '')
            user.role = 'HOD' if form.cleaned_data['designation'] == 'HOD' else 'FACULTY'
            user.save()
            fac.save()
            form.save_m2m()  # for assigned subjects
            messages.success(request, f"Faculty profile for '{faculty.display_name}' updated successfully.")
            return redirect('administration:faculty_list')
    else:
        form = FacultyEditForm(instance=faculty)

    return render(request, 'administration/edit_faculty.html', {
        'form': form,
        'faculty': faculty
    })

@admin_required
def delete_faculty_view(request, faculty_id):
    """Admin exclusive: Delete faculty member."""
    faculty = get_object_or_404(Faculty, id=faculty_id)
    user = faculty.user
    name = faculty.display_name
    faculty.delete()
    user.delete()
    messages.success(request, f"Faculty record '{name}' deleted successfully.")
    return redirect('administration:faculty_list')

@admin_required
def edit_student_view(request, student_id):
    """Admin exclusive: Edit student academic and personal records."""
    student = get_object_or_404(Student.objects.select_related('user', 'department'), id=student_id)

    if request.method == 'POST':
        form = StudentEditForm(request.POST, instance=student)
        if form.is_valid():
            st = form.save(commit=False)
            user = st.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.phone_number = form.cleaned_data.get('phone_number', '')
            user.save()
            st.save()
            messages.success(request, f"Student record for '{student.roll_number}' ({student.display_name}) updated successfully.")
            return redirect('administration:student_list')
    else:
        form = StudentEditForm(instance=student)

    return render(request, 'administration/edit_student.html', {
        'form': form,
        'student': student
    })

@admin_required
def delete_student_view(request, student_id):
    """Admin exclusive: Delete student record."""
    student = get_object_or_404(Student, id=student_id)
    user = student.user
    roll = student.roll_number
    student.delete()
    user.delete()
    messages.success(request, f"Student record '{roll}' deleted successfully.")
    return redirect('administration:student_list')

# ==========================================
# ADMIN RESULTS MANAGEMENT & DECLARATION
# ==========================================

# ==========================================
# ADMIN RESULTS MANAGEMENT & DECLARATION
# ==========================================

@admin_required
def results_management_view(request):
    """Admin Examination Results Portal: Final verification, approval, publishing, and locking of exam results."""
    exams = Exam.objects.all().order_by('-academic_year', '-semester', '-created_at')

    # All submission batches across lifecycle stages
    batches_qs = MarksSubmissionBatch.objects.select_related(
        'subject__department', 
        'exam', 
        'faculty__user', 
        'hod_reviewer',
        'exam_branch_reviewer',
        'admin_approver'
    ).all().order_by('-submitted_at', '-created_at')

    batch_filter = request.GET.get('batch_status')
    if batch_filter:
        batches = batches_qs.filter(status=batch_filter)
    else:
        batches = batches_qs

    pending_admin_count = batches_qs.filter(status__in=['SUBMITTED_TO_ADMIN', 'SUBMITTED']).count()
    pending_hod_count = batches_qs.filter(status='SUBMITTED_TO_HOD').count()
    exam_branch_ready_count = batches_qs.filter(status='APPROVED_BY_HOD').count()
    published_count = batches_qs.filter(status__in=['APPROVED_AND_PUBLISHED', 'VERIFIED_AND_POSTED']).count()
    returned_count = batches_qs.filter(status__in=['RETURNED_BY_HOD', 'RETURNED_BY_ADMIN', 'RETURNED']).count()

    # Quick summary telemetry for each exam
    exam_telemetry = []
    for ex in exams:
        marks = Marks.objects.filter(exam=ex)
        total_students_graded = marks.values('student').distinct().count()
        passed_students_count = 0
        
        # Check student pass rate
        student_ids = marks.values_list('student', flat=True).distinct()
        for sid in student_ids:
            st_marks = marks.filter(student_id=sid)
            if all(m.is_passed for m in st_marks):
                passed_students_count += 1

        pass_rate = round((passed_students_count / total_students_graded * 100), 1) if total_students_graded > 0 else 0.0

        exam_telemetry.append({
            'exam': ex,
            'total_students': total_students_graded,
            'passed_students': passed_students_count,
            'pass_rate': pass_rate,
            'total_marks_records': marks.count(),
        })

    # Create new exam if submitted
    if request.method == 'POST' and 'create_exam' in request.POST:
        name = request.POST.get('name')
        exam_type = request.POST.get('exam_type', 'SEMESTER_END')
        academic_year = request.POST.get('academic_year', '2024-2025')
        semester = int(request.POST.get('semester', 1))
        declaration_note = request.POST.get('declaration_note', '')

        ex = Exam.objects.create(
            name=name,
            exam_type=exam_type,
            academic_year=academic_year,
            semester=semester,
            declaration_note=declaration_note,
            is_published=False,  # Draft until officially published
            declared_at=None
        )
        messages.success(request, f"Exam '{ex.name}' created as draft. Publish when results are approved.")
        return redirect('administration:results_management')

    context = {
        'exam_telemetry': exam_telemetry,
        'exam_type_choices': Exam.EXAM_TYPE_CHOICES,
        'batches': batches,
        'selected_batch_status': batch_filter,
        'pending_admin_count': pending_admin_count,
        'pending_hod_count': pending_hod_count,
        'exam_branch_ready_count': exam_branch_ready_count,
        'published_count': published_count,
        'returned_count': returned_count,
    }
    return render(request, 'administration/results.html', context)

@admin_required
def review_batch_view(request, batch_id):
    """Admin final review and publication of exam result packages."""
    batch = get_object_or_404(
        MarksSubmissionBatch.objects.select_related('subject__department', 'exam', 'faculty__user', 'hod_reviewer', 'exam_branch_reviewer'), 
        id=batch_id
    )
    marks_records = Marks.objects.filter(
        subject=batch.subject, 
        exam=batch.exam
    ).select_related('student__user', 'student__department').order_by('student__roll_number')

    if request.method == 'POST':
        action = request.POST.get('action') # 'approve_and_publish' or 'return_to_exam_branch' or 'toggle_lock'
        admin_remarks = request.POST.get('admin_remarks', '').strip()

        if action in ('approve_and_publish', 'verify_and_post'):
            # Allow admin to tweak marks if adjustments were made
            for m in marks_records:
                internal_str = request.POST.get(f'internal_{m.student.id}', '')
                external_str = request.POST.get(f'external_{m.student.id}', '')
                if internal_str != '':
                    try:
                        m.internal_marks = float(internal_str)
                    except ValueError:
                        pass
                if external_str != '':
                    try:
                        m.external_marks = float(external_str)
                    except ValueError:
                        pass

                m.verification_status = 'APPROVED_AND_PUBLISHED'
                m.is_posted = True
                m.is_locked = True
                m.verified_by_admin = request.user
                m.approved_by_admin = request.user
                m.verified_at = timezone.now()
                m.published_at = timezone.now()
                m.admin_remarks = admin_remarks
                m.save()

            batch.status = 'APPROVED_AND_PUBLISHED'
            batch.verified_by = request.user
            batch.admin_approver = request.user
            batch.admin_approved_at = timezone.now()
            batch.verified_at = timezone.now()
            batch.admin_remarks = admin_remarks or "Verified, Approved and Officially Published by College Administration"
            batch.is_locked = True
            batch.save()

            # Ensure exam itself is marked as published
            batch.exam.is_published = True
            if not batch.exam.declared_at:
                batch.exam.declared_at = timezone.now()
            batch.exam.save()

            messages.success(request, f"Results for {batch.subject.code} ({batch.exam.name}) have been APPROVED & OFFICIALLY PUBLISHED live to students.")
            return redirect('administration:results_management')

        elif action == 'return_to_exam_branch':
            if not admin_remarks:
                admin_remarks = "Please re-verify student external marks and result compilation."

            batch.status = 'RETURNED_BY_ADMIN'
            batch.admin_remarks = admin_remarks
            batch.is_locked = False
            batch.save()

            marks_records.update(
                verification_status='RETURNED_BY_ADMIN',
                is_posted=False,
                is_locked=False,
                admin_remarks=admin_remarks
            )

            messages.warning(request, f"Result package for {batch.subject.code} RETURNED to Examination Branch for revision with remarks: '{admin_remarks}'.")
            return redirect('administration:results_management')

        elif action == 'toggle_lock':
            batch.is_locked = not batch.is_locked
            batch.save()
            marks_records.update(is_locked=batch.is_locked)
            state_str = "LOCKED" if batch.is_locked else "UNLOCKED for authorized correction"
            messages.info(request, f"Results for {batch.subject.code} are now {state_str}.")
            return redirect(f"{request.path}")

    context = {
        'batch': batch,
        'marks_records': marks_records,
    }
    return render(request, 'administration/review_batch.html', context)

@admin_required
def quick_verify_batch_view(request, batch_id):
    """Quick one-click verification and publication of result package."""
    batch = get_object_or_404(MarksSubmissionBatch, id=batch_id)
    batch.status = 'APPROVED_AND_PUBLISHED'
    batch.verified_by = request.user
    batch.admin_approver = request.user
    batch.admin_approved_at = timezone.now()
    batch.verified_at = timezone.now()
    batch.is_locked = True
    batch.admin_remarks = request.POST.get('remarks') or "Verified, Approved & Published by Administration"
    batch.save()

    batch.exam.is_published = True
    if not batch.exam.declared_at:
        batch.exam.declared_at = timezone.now()
    batch.exam.save()

    Marks.objects.filter(subject=batch.subject, exam=batch.exam).update(
        verification_status='APPROVED_AND_PUBLISHED',
        is_posted=True,
        is_locked=True,
        verified_by_admin=request.user,
        approved_by_admin=request.user,
        verified_at=timezone.now(),
        published_at=timezone.now(),
        admin_remarks=batch.admin_remarks
    )
    messages.success(request, f"Results for {batch.subject.code} ({batch.exam.name}) approved and published live to students.")
    return redirect('administration:results_management')

@admin_required
def exam_branch_entry_view(request):
    """Examination Branch Centre Portal: Receive HOD-approved internal marks, enter external marks, compile results, and submit to Admin."""
    departments = Department.objects.all()
    see_exams = Exam.objects.filter(exam_type='SEMESTER_END').order_by('-academic_year', '-semester')
    if not see_exams.exists():
        see_exams = Exam.objects.all().order_by('-academic_year', '-semester')

    selected_dept_id = request.GET.get('department')
    selected_exam_id = request.GET.get('exam')
    selected_subject_id = request.GET.get('subject')

    selected_dept = None
    selected_exam = None
    selected_subject = None
    dept_subjects = []
    students_data = []

    if selected_dept_id:
        selected_dept = get_object_or_404(Department, id=selected_dept_id)
    elif departments.exists():
        selected_dept = departments.first()

    if selected_exam_id:
        selected_exam = get_object_or_404(Exam, id=selected_exam_id)
    elif see_exams.exists():
        selected_exam = see_exams.first()

    if selected_dept and selected_exam:
        dept_subjects = Subject.objects.filter(department=selected_dept, semester=selected_exam.semester)
        if selected_subject_id:
            selected_subject = dept_subjects.filter(id=selected_subject_id).first()
        if not selected_subject and dept_subjects.exists():
            selected_subject = dept_subjects.first()

    if selected_dept and selected_exam and selected_subject:
        students = Student.objects.filter(
            department=selected_dept, 
            semester=selected_exam.semester
        ).select_related('user').order_by('roll_number')

        for st in students:
            m = Marks.objects.filter(student=st, subject=selected_subject, exam=selected_exam).first()
            
            # Auto-lookup student's HOD-verified internal CIE marks from faculty submissions
            prefilled_internal = None
            if not m or m.internal_marks == 0.0:
                verified_mid_records = Marks.objects.filter(
                    student=st,
                    subject=selected_subject,
                    exam__exam_type__in=['MID_TERM_1', 'MID_TERM_2', 'LAB_PRACTICAL'],
                    verification_status__in=['APPROVED_BY_HOD', 'SUBMITTED_TO_ADMIN', 'APPROVED_AND_PUBLISHED', 'VERIFIED_AND_POSTED']
                )
                if not verified_mid_records.exists():
                    verified_mid_records = Marks.objects.filter(
                        student=st,
                        subject=selected_subject,
                        exam__exam_type__in=['MID_TERM_1', 'MID_TERM_2', 'LAB_PRACTICAL']
                    )

                if verified_mid_records.exists():
                    prefilled_internal = max(r.internal_marks for r in verified_mid_records)

            students_data.append({
                'student': st,
                'marks': m,
                'prefilled_internal': prefilled_internal,
            })

    if request.method == 'POST':
        dept_id = request.POST.get('department_id')
        ex_id = request.POST.get('exam_id')
        subj_id = request.POST.get('subject_id')
        action = request.POST.get('action', 'submit_to_admin') # 'submit_to_admin' or 'save_draft'
        exam_branch_remarks = request.POST.get('exam_branch_remarks', '').strip() or 'Compiled by Examination Branch Centre'

        subj = get_object_or_404(Subject, id=subj_id)
        ex = get_object_or_404(Exam, id=ex_id)
        dept = get_object_or_404(Department, id=dept_id)

        target_students = Student.objects.filter(department=dept, semester=ex.semester)
        is_submitting = (action in ['submit_to_admin', 'post_results'])
        verif_status = 'SUBMITTED_TO_ADMIN' if is_submitting else 'DRAFT'

        # Update or create batch
        fac = Faculty.objects.filter(assigned_subjects=subj).first() or Faculty.objects.filter(department=dept).first()
        if fac:
            batch, _ = MarksSubmissionBatch.objects.update_or_create(
                subject=subj,
                exam=ex,
                faculty=fac,
                defaults={
                    'status': verif_status,
                    'exam_branch_reviewer': request.user,
                    'exam_branch_submitted_at': timezone.now() if is_submitting else None,
                    'exam_branch_remarks': exam_branch_remarks,
                }
            )
        else:
            batch = None

        for st in target_students:
            int_str = request.POST.get(f'internal_{st.id}', '')
            ext_str = request.POST.get(f'external_{st.id}', '')

            try:
                internal = float(int_str) if int_str != '' else 0.0
            except ValueError:
                internal = 0.0

            try:
                external = float(ext_str) if ext_str != '' else 0.0
            except ValueError:
                external = 0.0

            total = internal + external
            grade = Marks.calculate_grade(total)
            is_passed = total >= 40.0 and (external >= 25.0 if external > 0 else True)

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
                    'verification_status': verif_status,
                    'is_posted': False,  # Only Admin publishes live to students!
                    'compiled_by_exam_branch': request.user if is_submitting else None,
                    'admin_remarks': "Compiled by Examination Branch Centre" if is_submitting else "Draft - Exam Branch Entry",
                }
            )

        if is_submitting:
            messages.success(request, f"End-Semester Examination results for {subj.code} ({ex.name}) compiled and SUBMITTED TO ADMIN for final approval & publication.")
        else:
            messages.info(request, f"Draft End-Semester marks saved for {subj.code}. (Not yet submitted to Admin).")

        return redirect(f"{request.path}?department={dept.id}&exam={ex.id}&subject={subj.id}")

    context = {
        'departments': departments,
        'see_exams': see_exams,
        'selected_dept': selected_dept,
        'selected_exam': selected_exam,
        'selected_subject': selected_subject,
        'dept_subjects': dept_subjects,
        'students_data': students_data,
    }
    return render(request, 'administration/exam_branch_entry.html', context)

@admin_required
def publish_exam_results_view(request, exam_id):
    """Toggle official publication status for an examination."""
    exam = get_object_or_404(Exam, id=exam_id)
    exam.is_published = not exam.is_published
    if exam.is_published:
        exam.declared_at = timezone.now()
        exam.declaration_note = request.POST.get('declaration_note') or f"Official results declared by Examination Cell on {timezone.now().strftime('%b %d, %Y')}."
        msg = f"Results for '{exam.name}' (Sem {exam.semester}) are now OFFICIALLY PUBLISHED and visible to students."
    else:
        msg = f"Results for '{exam.name}' have been reverted to DRAFT / UNPUBLISHED status."
    
    exam.save()
    messages.success(request, msg)
    return redirect('administration:results_management')

@admin_required
def admin_exam_marks_view(request, exam_id):
    """View, enter, edit, and post marks records for a specific examination."""
    exam = get_object_or_404(Exam, id=exam_id)
    marks_list = Marks.objects.filter(exam=exam).select_related('student__user', 'student__department', 'subject').order_by('student__roll_number', 'subject__code')

    dept_filter = request.GET.get('dept')
    if dept_filter:
        marks_list = marks_list.filter(student__department_id=dept_filter)

    if request.method == 'POST':
        action = request.POST.get('action', 'save_and_post')  # 'save_and_post' or 'save_draft'
        is_posted_val = (action == 'save_and_post')
        verif_status = 'VERIFIED_AND_POSTED' if is_posted_val else 'DRAFT'

        updated_count = 0
        for m in marks_list:
            int_str = request.POST.get(f'internal_{m.id}', '')
            ext_str = request.POST.get(f'external_{m.id}', '')
            if int_str != '':
                try:
                    m.internal_marks = float(int_str)
                except ValueError:
                    pass
            if ext_str != '':
                try:
                    m.external_marks = float(ext_str)
                except ValueError:
                    pass
            m.verification_status = verif_status
            m.is_posted = is_posted_val
            if is_posted_val:
                m.verified_by_admin = request.user
                m.verified_at = timezone.now()
                m.admin_remarks = m.admin_remarks or "Verified and Posted by Examination Branch"
            m.save()
            updated_count += 1

        if is_posted_val:
            messages.success(request, f"Successfully updated and officially posted {updated_count} marks records for {exam.name}.")
        else:
            messages.info(request, f"Saved draft updates for {updated_count} student marks records.")

        redirect_url = request.path
        if dept_filter:
            redirect_url += f"?dept={dept_filter}"
        return redirect(redirect_url)

    departments = Department.objects.all()

    context = {
        'exam': exam,
        'marks_list': marks_list,
        'departments': departments,
        'selected_dept': dept_filter,
    }
    return render(request, 'administration/exam_marks.html', context)

