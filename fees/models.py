from django.db import models
from django.conf import settings
from decimal import Decimal
import uuid

class FeeCategory(models.TextChoices):
    TUITION = 'TUITION', 'College Tuition Fee'
    EXAM = 'EXAM', 'Semester Examination Fee'
    LAB = 'LAB', 'Laboratory & Practical Fee'
    LIBRARY = 'LIBRARY', 'Library & Tech Infrastructure Fee'
    HOSTEL_TRANSPORT = 'HOSTEL_TRANSPORT', 'Hostel / Bus Transport Fee'
    OTHER = 'OTHER', 'Other Amenities & Special Fee'

class FeeStatus(models.TextChoices):
    PAID = 'PAID', 'Fully Paid'
    PARTIAL = 'PARTIAL', 'Partially Paid'
    PENDING = 'PENDING', 'Pending Payment'
    OVERDUE = 'OVERDUE', 'Overdue / Late Fine'
    WAIVED = 'WAIVED', 'Waived / Scholarship'

class FeeStructure(models.Model):
    department = models.ForeignKey(
        'academics.Department',
        on_delete=models.CASCADE,
        related_name='fee_structures',
        null=True,
        blank=True,
        help_text="Leave blank if applicable across all departments."
    )
    semester = models.PositiveSmallIntegerField(default=1)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    category = models.CharField(
        max_length=30,
        choices=FeeCategory.choices,
        default=FeeCategory.TUITION
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['academic_year', 'semester', 'category']

    def __str__(self):
        dept_code = self.department.code if self.department else "ALL"
        return f"[{dept_code} Sem {self.semester}] {self.title} - Rs. {self.amount}"


class StudentFee(models.Model):
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='fee_records'
    )
    fee_structure = models.ForeignKey(
        FeeStructure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_demands'
    )
    category = models.CharField(
        max_length=30,
        choices=FeeCategory.choices,
        default=FeeCategory.TUITION
    )
    title = models.CharField(max_length=150)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    semester = models.PositiveSmallIntegerField(default=1)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(
        max_length=20,
        choices=FeeStatus.choices,
        default=FeeStatus.PENDING
    )
    due_date = models.DateField()
    challan_number = models.CharField(max_length=50, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-academic_year', 'semester', 'due_date']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['challan_number']),
        ]

    def save(self, *args, **kwargs):
        if not self.challan_number:
            uid = uuid.uuid4().hex[:6].upper()
            dept_code = self.student.department.code if self.student.department else "CLG"
            self.challan_number = f"CHL-{dept_code}-{self.student.roll_number}-{uid}"

        # Update status based on paid_amount vs amount
        if self.paid_amount >= self.amount:
            self.status = FeeStatus.PAID
        elif self.paid_amount > Decimal('0.00'):
            self.status = FeeStatus.PARTIAL
        elif self.status != FeeStatus.WAIVED:
            self.status = FeeStatus.PENDING

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.roll_number} - {self.title} (Rs. {self.paid_amount}/{self.amount}) [{self.get_status_display()}]"

    @property
    def balance_amount(self):
        return max(Decimal('0.00'), self.amount - self.paid_amount)

    @property
    def badge_class(self):
        mapping = {
            FeeStatus.PAID: 'bg-success',
            FeeStatus.PARTIAL: 'bg-warning text-dark',
            FeeStatus.PENDING: 'bg-danger',
            FeeStatus.OVERDUE: 'bg-dark',
            FeeStatus.WAIVED: 'bg-info text-dark',
        }
        return mapping.get(self.status, 'bg-secondary')

    @property
    def category_badge_class(self):
        mapping = {
            FeeCategory.TUITION: 'bg-primary',
            FeeCategory.EXAM: 'bg-purple-subtle text-purple border',
            FeeCategory.LAB: 'bg-info-subtle text-info-emphasis border',
            FeeCategory.LIBRARY: 'bg-warning-subtle text-dark border',
            FeeCategory.HOSTEL_TRANSPORT: 'bg-secondary',
            FeeCategory.OTHER: 'bg-light text-dark border',
        }
        return mapping.get(self.category, 'bg-primary')


class FeePayment(models.Model):
    PAYMENT_MODES = (
        ('ONLINE_UPI', 'Online UPI (GPay / PhonePe / Paytm)'),
        ('NET_BANKING', 'Internet Banking'),
        ('DEBIT_CARD', 'Debit / Credit Card'),
        ('DEMAND_DRAFT', 'Bank Demand Draft (DD)'),
        ('CASH_COUNTER', 'Campus Fee Accounts Counter'),
    )

    student_fee = models.ForeignKey(
        StudentFee,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='fee_payments'
    )
    transaction_id = models.CharField(max_length=100, unique=True)
    receipt_number = models.CharField(max_length=60, unique=True, blank=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=30, choices=PAYMENT_MODES, default='ONLINE_UPI')
    payment_date = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_payments'
    )
    remarks = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-payment_date']

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            uid = uuid.uuid4().hex[:6].upper()
            self.receipt_number = f"RCP-2024-{uid}"
        
        super().save(*args, **kwargs)

        # Update student fee paid_amount
        total_paid = self.student_fee.payments.filter(is_verified=True).aggregate(
            total=models.Sum('amount_paid')
        )['total'] or Decimal('0.00')
        self.student_fee.paid_amount = total_paid
        self.student_fee.save()

    def __str__(self):
        return f"Receipt {self.receipt_number} - Rs. {self.amount_paid} ({self.student.roll_number})"
