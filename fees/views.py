from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from decimal import Decimal
import uuid

from accounts.decorators import student_required, admin_required
from accounts.models import User
from students.models import Student
from academics.models import Department
from communication.models import Message
from .models import StudentFee, FeePayment, FeeStructure, FeeCategory, FeeStatus
from .forms import (
    FeePaymentSimulationForm,
    StudentFeeInquiryForm,
    FeeDemandCreateForm,
    AdminManualPaymentForm
)

# ==========================================
# STUDENT FEE PORTAL VIEWS
# ==========================================

@student_required
def student_fees_view(request):
    """Student Fee Dashboard: breakdown of College, Exam, Lab, Library, and Other fees."""
    student = get_object_or_404(Student.objects.select_related('department', 'user'), user=request.user)
    
    # Filter by category if requested
    category_filter = request.GET.get('cat')
    status_filter = request.GET.get('status')

    fee_records = StudentFee.objects.filter(student=student)
    
    if category_filter:
        fee_records = fee_records.filter(category=category_filter)
    if status_filter:
        fee_records = fee_records.filter(status=status_filter)

    # Aggregates across all fees for this student
    all_fees = StudentFee.objects.filter(student=student)
    total_demanded = all_fees.aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
    total_paid = all_fees.aggregate(t=Sum('paid_amount'))['t'] or Decimal('0.00')
    total_pending = max(Decimal('0.00'), total_demanded - total_paid)
    
    today = timezone.now().date()
    overdue_count = all_fees.filter(due_date__lt=today, paid_amount__lt=models_f_expression if False else 0).count()
    overdue_fees = [f for f in all_fees if f.due_date < today and f.balance_amount > 0]
    overdue_count = len(overdue_fees)

    # Category summaries
    categories_summary = []
    for cat_code, cat_label in FeeCategory.choices:
        cat_fees = all_fees.filter(category=cat_code)
        c_dem = cat_fees.aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
        c_paid = cat_fees.aggregate(t=Sum('paid_amount'))['t'] or Decimal('0.00')
        categories_summary.append({
            'code': cat_code,
            'label': cat_label,
            'demanded': c_dem,
            'paid': c_paid,
            'pending': max(Decimal('0.00'), c_dem - c_paid),
            'count': cat_fees.count(),
        })

    # Payment transactions history
    payment_history = FeePayment.objects.filter(student=student).select_related('student_fee').order_by('-payment_date')

    # Forms
    inquiry_form = StudentFeeInquiryForm()

    context = {
        'student': student,
        'fee_records': fee_records,
        'total_demanded': total_demanded,
        'total_paid': total_paid,
        'total_pending': total_pending,
        'overdue_count': overdue_count,
        'categories_summary': categories_summary,
        'payment_history': payment_history,
        'inquiry_form': inquiry_form,
        'selected_cat': category_filter,
        'selected_status': status_filter,
        'fee_categories': FeeCategory.choices,
        'fee_statuses': FeeStatus.choices,
    }
    return render(request, 'students/fees.html', context)


@student_required
def fee_pay_view(request, fee_id):
    """Simulate online payment for a specific fee demand."""
    student = get_object_or_404(Student, user=request.user)
    fee = get_object_or_404(StudentFee, id=fee_id, student=student)

    if fee.balance_amount <= Decimal('0.00'):
        messages.info(request, f"Fee '{fee.title}' is already fully paid!")
        return redirect('fees:student_fees')

    if request.method == 'POST':
        form = FeePaymentSimulationForm(request.POST)
        if form.is_valid():
            amount_to_pay = form.cleaned_data['amount_paid']
            
            if amount_to_pay <= Decimal('0.00'):
                messages.error(request, "Payment amount must be greater than zero.")
                return redirect('fees:student_fees')

            if amount_to_pay > fee.balance_amount:
                amount_to_pay = fee.balance_amount

            # Auto transaction ID if not provided
            txn_id = form.cleaned_data.get('transaction_id')
            if not txn_id:
                txn_id = f"TXN{timezone.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4].upper()}"

            payment = FeePayment.objects.create(
                student_fee=fee,
                student=student,
                amount_paid=amount_to_pay,
                payment_mode=form.cleaned_data['payment_mode'],
                transaction_id=txn_id,
                remarks=form.cleaned_data.get('remarks') or f"Online Payment for {fee.title}",
                is_verified=True
            )

            messages.success(request, f"Payment of Rs. {amount_to_pay} for '{fee.title}' successful! Receipt generated: {payment.receipt_number}")
            return redirect('fees:receipt', payment_id=payment.id)
        else:
            messages.error(request, "Invalid payment details submitted.")
    
    return redirect('fees:student_fees')


@login_required
def fee_receipt_view(request, payment_id):
    """View and print official Fee Receipt."""
    payment = get_object_or_404(
        FeePayment.objects.select_related('student__user', 'student__department', 'student_fee'),
        id=payment_id
    )

    # Permission check: Student owner or Admin
    if not (request.user.is_admin_role or request.user.is_superuser or (hasattr(request.user, 'student_profile') and payment.student == request.user.student_profile)):
        messages.error(request, "You do not have permission to view this receipt.")
        return redirect('accounts:profile')

    context = {
        'payment': payment,
        'fee': payment.student_fee,
        'student': payment.student,
    }
    return render(request, 'students/fee_receipt.html', context)


@student_required
def fee_inquiry_submit_view(request):
    """Submit a Fee Concession / Payment Inquiry directly from Student to College Admin."""
    student = get_object_or_404(Student, user=request.user)

    if request.method == 'POST':
        form = StudentFeeInquiryForm(request.POST, request.FILES)
        if form.is_valid():
            inquiry_type = form.cleaned_data['inquiry_type']
            subject = form.cleaned_data['subject']
            details = form.cleaned_data['details']
            doc = form.cleaned_data.get('supporting_document')

            full_body = (
                f"[FEE INQUIRY / CONCESSION APPLICATION]\n"
                f"Student: {student.roll_number} - {student.display_name} ({student.department.code}, Sem {student.semester})\n"
                f"Inquiry Type: {dict(StudentFeeInquiryForm.INQUIRY_TYPES).get(inquiry_type, inquiry_type)}\n\n"
                f"Details:\n{details}"
            )

            # Send Message to College Admin via communication system
            admin_user = User.objects.filter(role='ADMIN').first() or User.objects.filter(is_superuser=True).first()

            msg = Message.objects.create(
                sender=request.user,
                recipient=admin_user,
                recipient_role='ADMIN',
                category='ADMIN_SUPPORT',
                subject=f"[{inquiry_type}] {subject}",
                body=full_body,
                attachment=doc,
                department=student.department
            )

            messages.success(request, f"Your fee inquiry '{subject}' has been submitted directly to the College Administration (Ref: MSG-{msg.id}). Track responses in your Message Box.")
            return redirect('fees:student_fees')
        else:
            messages.error(request, "Please correct the errors in the fee inquiry form.")

    return redirect('fees:student_fees')


# ==========================================
# ADMIN FEE MANAGEMENT VIEWS
# ==========================================

@admin_required
def admin_fees_dashboard_view(request):
    """Admin College Fee Dashboard: campus collections telemetry, student ledgers, search & filter."""
    dept_filter = request.GET.get('dept')
    sem_filter = request.GET.get('sem')
    cat_filter = request.GET.get('cat')
    status_filter = request.GET.get('status')
    query = request.GET.get('q')

    student_fees = StudentFee.objects.select_related('student__user', 'student__department').all()

    if dept_filter:
        student_fees = student_fees.filter(student__department_id=dept_filter)
    if sem_filter:
        student_fees = student_fees.filter(student__semester=sem_filter)
    if cat_filter:
        student_fees = student_fees.filter(category=cat_filter)
    if status_filter:
        student_fees = student_fees.filter(status=status_filter)
    if query:
        student_fees = student_fees.filter(
            Q(student__roll_number__icontains=query) |
            Q(student__user__first_name__icontains=query) |
            Q(student__user__last_name__icontains=query) |
            Q(challan_number__icontains=query) |
            Q(title__icontains=query)
        )

    # Campus Totals
    all_fees = StudentFee.objects.all()
    total_demanded = all_fees.aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
    total_collected = all_fees.aggregate(t=Sum('paid_amount'))['t'] or Decimal('0.00')
    total_pending = max(Decimal('0.00'), total_demanded - total_collected)
    
    total_paid_count = all_fees.filter(status='PAID').count()
    total_pending_count = all_fees.filter(status__in=['PENDING', 'PARTIAL']).count()

    # Recent payments across campus
    recent_payments = FeePayment.objects.select_related('student__user', 'student_fee').order_by('-payment_date')[:8]

    departments = Department.objects.all()
    demand_form = FeeDemandCreateForm()
    manual_payment_form = AdminManualPaymentForm()

    context = {
        'student_fees': student_fees,
        'total_demanded': total_demanded,
        'total_collected': total_collected,
        'total_pending': total_pending,
        'total_paid_count': total_paid_count,
        'total_pending_count': total_pending_count,
        'recent_payments': recent_payments,
        'departments': departments,
        'demand_form': demand_form,
        'manual_payment_form': manual_payment_form,
        'selected_dept': dept_filter,
        'selected_sem': sem_filter,
        'selected_cat': cat_filter,
        'selected_status': status_filter,
        'query': query,
        'fee_categories': FeeCategory.choices,
        'fee_statuses': FeeStatus.choices,
    }
    return render(request, 'administration/fees.html', context)


@admin_required
def admin_fee_demand_create_view(request):
    """Admin issues new fee demand to all students, specific department/semester, or individual student."""
    if request.method == 'POST':
        form = FeeDemandCreateForm(request.POST)
        if form.is_valid():
            target_type = form.cleaned_data['target_type']
            category = form.cleaned_data['category']
            title = form.cleaned_data['title']
            amount = form.cleaned_data['amount']
            due_date = form.cleaned_data['due_date']
            academic_year = form.cleaned_data['academic_year']

            # Target students
            if target_type == 'ALL':
                students = Student.objects.all()
            elif target_type == 'DEPT_SEM':
                dept = form.cleaned_data.get('target_dept')
                sem = form.cleaned_data.get('target_semester')
                students = Student.objects.all()
                if dept:
                    students = students.filter(department=dept)
                if sem:
                    students = students.filter(semester=sem)
            elif target_type == 'SINGLE':
                roll = form.cleaned_data.get('target_student_roll', '').strip().upper()
                students = Student.objects.filter(roll_number__iexact=roll)
            else:
                students = Student.objects.none()

            created_count = 0
            for st in students:
                StudentFee.objects.create(
                    student=st,
                    category=category,
                    title=title,
                    academic_year=academic_year,
                    semester=st.semester,
                    amount=amount,
                    due_date=due_date
                )
                created_count += 1

            messages.success(request, f"Successfully created '{title}' fee demand (Rs. {amount}) for {created_count} students.")
            return redirect('fees:admin_fees')
        else:
            messages.error(request, "Please correct the errors in the fee demand form.")

    return redirect('fees:admin_fees')


@admin_required
def admin_fee_manual_collect_view(request, fee_id):
    """Admin records manual offline / bank counter payment for a student."""
    fee = get_object_or_404(StudentFee.objects.select_related('student'), id=fee_id)

    if request.method == 'POST':
        form = AdminManualPaymentForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount_paid']
            mode = form.cleaned_data['payment_mode']
            txn_id = form.cleaned_data['transaction_id'] or f"OFFLINE-{timezone.now().strftime('%Y%m%d%H%M')}-{uuid.uuid4().hex[:4].upper()}"
            remarks = form.cleaned_data.get('remarks') or f"Recorded by Admin {request.user.username}"

            payment = FeePayment.objects.create(
                student_fee=fee,
                student=fee.student,
                amount_paid=amount,
                payment_mode=mode,
                transaction_id=txn_id,
                remarks=remarks,
                is_verified=True,
                verified_by=request.user
            )

            messages.success(request, f"Recorded payment of Rs. {amount} for {fee.student.roll_number}. Receipt: {payment.receipt_number}")
            return redirect('fees:admin_fees')
        else:
            messages.error(request, "Invalid payment details submitted.")

    return redirect('fees:admin_fees')
