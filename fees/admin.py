from django.contrib import admin
from .models import FeeStructure, StudentFee, FeePayment

@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'department', 'semester', 'amount', 'due_date', 'academic_year')
    list_filter = ('category', 'department', 'semester', 'academic_year')
    search_fields = ('title', 'description')

@admin.register(StudentFee)
class StudentFeeAdmin(admin.ModelAdmin):
    list_display = ('challan_number', 'student', 'category', 'title', 'amount', 'paid_amount', 'status', 'due_date')
    list_filter = ('category', 'status', 'academic_year', 'semester')
    search_fields = ('challan_number', 'student__roll_number', 'student__user__first_name', 'student__user__last_name', 'title')

@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'student', 'student_fee', 'amount_paid', 'payment_mode', 'transaction_id', 'payment_date', 'is_verified')
    list_filter = ('payment_mode', 'is_verified', 'payment_date')
    search_fields = ('receipt_number', 'transaction_id', 'student__roll_number')
