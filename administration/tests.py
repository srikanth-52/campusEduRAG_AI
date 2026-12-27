import io
from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
from academics.models import Department
from students.models import Student
from faculty.models import Faculty

class StudentAndFacultyManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='testpassword123',
            role='ADMIN'
        )
        self.dept = Department.objects.create(name='Computer Science & Engineering', code='CSE')
        self.client.force_login(self.admin_user)

    def test_single_student_enrollment(self):
        url = reverse('administration:student_list')
        response = self.client.post(url, {
            'first_name': 'Test',
            'last_name': 'Student',
            'roll_number': '23CS999',
            'username': '23cs999',
            'email': 'student999@test.com',
            'password': 'password123',
            'department': self.dept.id,
            'year': 2,
            'semester': 3,
            'section': 'A',
            'batch_year': '2023-2027',
            'cgpa': 9.0
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(roll_number='23CS999').exists())
        self.assertTrue(User.objects.filter(username='23cs999').exists())

    def test_duplicate_student_validation(self):
        # Create initial student
        u = User.objects.create_user(username='23cs100', email='s100@test.com', password='pass', role='STUDENT')
        Student.objects.create(user=u, roll_number='23CS100', department=self.dept)

        url = reverse('administration:student_list')
        # Try creating with duplicate roll number
        response = self.client.post(url, {
            'first_name': 'Another',
            'last_name': 'Student',
            'roll_number': '23CS100',
            'username': '23cs100_diff',
            'email': 'different@test.com',
            'password': 'password123',
            'department': self.dept.id,
            'year': 2,
            'semester': 3,
            'section': 'A',
            'batch_year': '2023-2027',
            'cgpa': 8.0
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student with Roll Number &#x27;23CS100&#x27; already exists.")

    def test_single_faculty_registration(self):
        url = reverse('administration:faculty_list')
        response = self.client.post(url, {
            'first_name': 'Test',
            'last_name': 'Professor',
            'username': 'prof_test',
            'email': 'proftest@test.com',
            'password': 'password123',
            'employee_id': 'FAC_TEST_01',
            'department': self.dept.id,
            'designation': 'ASST_PROF',
            'qualification': 'Ph.D',
            'specialization': 'Algorithms'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Faculty.objects.filter(employee_id='FAC_TEST_01').exists())

    def test_student_csv_template_download(self):
        url = reverse('administration:student_csv_template')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertIn('roll_number', response.content.decode('utf-8'))

    def test_faculty_csv_template_download(self):
        url = reverse('administration:faculty_csv_template')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertIn('employee_id', response.content.decode('utf-8'))

    def test_student_bulk_csv_upload(self):
        csv_content = (
            "first_name,last_name,roll_number,email,department_code,year,semester,section,batch_year,cgpa,password\n"
            "Bulk1,Student,23CS801,b1@test.com,CSE,2,3,A,2023-2027,8.5,pass123\n"
            "Bulk2,Student,23CS802,b2@test.com,CSE,2,3,B,2023-2027,9.1,pass123\n"
        )
        csv_file = SimpleUploadedFile("students.csv", csv_content.encode('utf-8'), content_type="text/csv")
        
        url = reverse('administration:student_bulk_upload')
        response = self.client.post(url, {'csv_file': csv_file})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(roll_number='23CS801').exists())
        self.assertTrue(Student.objects.filter(roll_number='23CS802').exists())

    def test_faculty_bulk_csv_upload(self):
        csv_content = (
            "first_name,last_name,username,email,employee_id,department_code,designation,qualification,specialization,password\n"
            "BulkFac1,Kumar,fac_bulk1,fac1@test.com,FAC_BULK_01,CSE,ASST_PROF,Ph.D,AI,pass123\n"
            "BulkFac2,Singh,fac_bulk2,fac2@test.com,FAC_BULK_02,CSE,ASSOC_PROF,M.Tech,Systems,pass123\n"
        )
        csv_file = SimpleUploadedFile("faculty.csv", csv_content.encode('utf-8'), content_type="text/csv")
        
        url = reverse('administration:faculty_bulk_upload')
        response = self.client.post(url, {'csv_file': csv_file})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Faculty.objects.filter(employee_id='FAC_BULK_01').exists())
        self.assertTrue(Faculty.objects.filter(employee_id='FAC_BULK_02').exists())
