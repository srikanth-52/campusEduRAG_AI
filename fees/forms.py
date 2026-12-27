from django import forms
from decimal import Decimal
from .models import StudentFee, FeePayment, FeeCategory, FeeStructure
from academics.models import Department
from students.models import Student

class FeePaymentSimulationForm(forms.ModelForm):
    payment_mode = forms.ChoiceField(
        choices=FeePayment.PAYMENT_MODES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Payment Mode"
    )
    amount_paid = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label="Amount to Pay (Rs.)"
    )
    transaction_id = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional: Auto-generated if left blank'}),
        label="UPI / Bank Reference (Optional)"
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional note / remarks'}),
        label="Remarks"
    )

    class Meta:
        model = FeePayment
        fields = ['payment_mode', 'amount_paid', 'transaction_id', 'remarks']


class StudentFeeInquiryForm(forms.Form):
    INQUIRY_TYPES = (
        ('CONCESSION', 'Academic Merit / Need-Based Fee Concession'),
        ('INSTALLMENT', 'Semester Fee Installment Request'),
        ('VERIFICATION', 'Payment Verification / Receipt Issue'),
        ('EXAM_FEE', 'Semester Exam / Hall Ticket Clearance Issue'),
        ('GENERAL', 'Other Fee Inquiry'),
    )

    inquiry_type = forms.ChoiceField(
        choices=INQUIRY_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Inquiry Category"
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Request for Fee Concession for Sem 3'}),
        label="Subject / Topic"
    )
    details = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Explain your fee query, concession reason, or payment issue...'}),
        label="Details & Justification"
    )
    supporting_document = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        label="Supporting Document (Income Cert / Receipt / Medical)"
    )


class FeeDemandCreateForm(forms.ModelForm):
    target_type = forms.ChoiceField(
        choices=(
            ('ALL', 'All Enrolled Students'),
            ('DEPT_SEM', 'Specific Department & Semester'),
            ('SINGLE', 'Individual Student (by Roll Number)'),
        ),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_target_type'}),
        label="Target Audience"
    )
    target_dept = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Department"
    )
    target_semester = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=8,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 3'}),
        label="Semester"
    )
    target_student_roll = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 23CS001'}),
        label="Student Roll Number"
    )

    class Meta:
        model = FeeStructure
        fields = ['category', 'title', 'amount', 'due_date', 'academic_year', 'description']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sem 3 Laboratory & Project Fee'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Amount in Rs.'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'academic_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2024-2025'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional details/instructions...'}),
        }


class AdminManualPaymentForm(forms.ModelForm):
    class Meta:
        model = FeePayment
        fields = ['amount_paid', 'payment_mode', 'transaction_id', 'remarks']
        widgets = {
            'amount_paid': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'payment_mode': forms.Select(attrs={'class': 'form-select'}),
            'transaction_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Receipt / DD / Ref No'}),
            'remarks': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Recorded at counter / manual verification'}),
        }
