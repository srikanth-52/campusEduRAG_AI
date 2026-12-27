from django.test import TestCase, Client
from django.urls import reverse
from decimal import Decimal
from datetime import date
from accounts.models import User
from academics.models import Department
from students.models import Student
from communication.models import Message
from fees.models import FeeStructure, StudentFee, FeePayment, FeeCategory, FeeStatus

class FeeManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='Computer Science & Engineering', code='CSE')

        # Admin User
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='password123',
            role='ADMIN'
        )

        # Student User
        self.stud_user = User.objects.create_user(
            username='23cs001',
            email='srikanth@test.com',
            password='password123',
            role='STUDENT',
            first_name='Srikanth',
            last_name='Verma'
        )
        self.student = Student.objects.create(
            user=self.stud_user,
            roll_number='23CS001',
            department=self.dept,
            year=2,
            semester=3
        )

        # Fee Demands
        self.tuition_fee = StudentFee.objects.create(
            student=self.student,
            category=FeeCategory.TUITION,
            title='B.Tech Semester 3 College Tuition Fee',
            academic_year='2024-2025',
            semester=3,
            amount=Decimal('60000.00'),
            due_date=date(2024, 9, 30)
        )

        self.exam_fee = StudentFee.objects.create(
            student=self.student,
            category=FeeCategory.EXAM,
            title='Semester End Regular Examination Fee (SEE)',
            academic_year='2024-2025',
            semester=3,
            amount=Decimal('1800.00'),
            due_date=date(2024, 10, 15)
        )

    def test_student_fee_portal_access(self):
        """Student can view their fee dashboard and category breakdown"""
        self.client.login(username='23cs001', password='password123')
        response = self.client.get(reverse('fees:student_fees'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'B.Tech Semester 3 College Tuition Fee')
        self.assertContains(response, 'Semester End Regular Examination Fee (SEE)')
        self.assertEqual(response.context['total_demanded'], Decimal('61800.00'))

    def test_student_fee_payment_simulation(self):
        """Student pays exam fee online and generates an official receipt"""
        self.client.login(username='23cs001', password='password123')
        pay_url = reverse('fees:pay', args=[self.exam_fee.id])
        response = self.client.post(pay_url, {
            'amount_paid': '1800.00',
            'payment_mode': 'ONLINE_UPI',
            'transaction_id': 'TEST-UPI-998811'
        })
        self.assertEqual(response.status_code, 302)
        
        # Verify fee updated to PAID
        self.exam_fee.refresh_from_db()
        self.assertEqual(self.exam_fee.status, FeeStatus.PAID)
        self.assertEqual(self.exam_fee.paid_amount, Decimal('1800.00'))
        self.assertEqual(self.exam_fee.balance_amount, Decimal('0.00'))

        # Verify receipt
        payment = FeePayment.objects.filter(student_fee=self.exam_fee).first()
        self.assertIsNotNone(payment)
        self.assertEqual(payment.amount_paid, Decimal('1800.00'))

        # View receipt page
        receipt_res = self.client.get(reverse('fees:receipt', args=[payment.id]))
        self.assertEqual(receipt_res.status_code, 200)
        self.assertContains(receipt_res, payment.receipt_number)

    def test_student_to_admin_fee_inquiry(self):
        """Student submits fee concession / installment request to Admin"""
        self.client.login(username='23cs001', password='password123')
        inquiry_url = reverse('fees:inquiry_submit')
        response = self.client.post(inquiry_url, {
            'inquiry_type': 'CONCESSION',
            'subject': 'Academic Merit 50% Tuition Fee Waiver',
            'details': 'Sir, my CGPA in previous year is 9.6. Applying for 50% tuition waiver.'
        })
        self.assertEqual(response.status_code, 302)

        # Verify message created in communication app addressed to ADMIN
        msg = Message.objects.filter(sender=self.stud_user, recipient_role='ADMIN').first()
        self.assertIsNotNone(msg)
        self.assertEqual(msg.category, 'ADMIN_SUPPORT')
        self.assertIn('Academic Merit 50% Tuition Fee Waiver', msg.subject)

    def test_admin_fee_management_and_collection(self):
        """Admin views campus fee ledger and collects manual counter payment"""
        self.client.login(username='admin_test', password='password123')
        admin_fees_url = reverse('fees:admin_fees')
        response = self.client.get(admin_fees_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_demanded'], Decimal('61800.00'))

        # Admin collects offline payment for tuition fee
        collect_url = reverse('fees:admin_collect', args=[self.tuition_fee.id])
        collect_res = self.client.post(collect_url, {
            'amount_paid': '60000.00',
            'payment_mode': 'CASH_COUNTER',
            'transaction_id': 'CTR-REC-001',
            'remarks': 'Cash counter payment'
        })
        self.assertEqual(collect_res.status_code, 302)
        self.tuition_fee.refresh_from_db()
        self.assertEqual(self.tuition_fee.status, FeeStatus.PAID)
