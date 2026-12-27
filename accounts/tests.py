from django.test import TestCase, Client
from accounts.models import User
from students.models import Student
from academics.models import Department
from rag.rag_pipeline import query_rag

class StudentPortalTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='Computer Science & Engineering', code='CSE')
        self.student_user = User.objects.create_user(
            username='23cs001',
            password='student123',
            role='STUDENT',
            first_name='Srikanth',
            last_name='Verma'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            roll_number='23CS001',
            department=self.dept,
            year=2,
            semester=3,
            section='A',
            cgpa=8.8
        )
        self.admin_user = User.objects.create_superuser(
            username='admin',
            password='admin123',
            role='ADMIN',
            email='admin@campus.edu'
        )

    def test_student_roll_number_login(self):
        """Verify student can log in using roll number"""
        response = self.client.post('/login/', {
            'username': '23CS001',
            'password': 'student123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, '/dashboard/', target_status_code=302)

    def test_dashboard_redirect_for_student(self):
        """Verify student is redirected to student dashboard"""
        self.client.login(username='23cs001', password='student123')
        response = self.client.get('/dashboard/')
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, '/students/dashboard/')

    def test_admin_access_control(self):
        """Verify student cannot access administration dashboard"""
        self.client.login(username='23cs001', password='student123')
        response = self.client.get('/administration/dashboard/')
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, '/dashboard/', target_status_code=302)

    def test_rag_pipeline_execution(self):
        """Verify RAG query pipeline retrieves grounded response"""
        result = query_rag("What is the minimum attendance requirement for semester exams?", user=self.student_user)
        self.assertIn('answer', result)
        self.assertTrue(len(result['answer']) > 0)
        self.assertIn('sources', result)

    def test_chatbot_api_endpoint(self):
        """Verify chatbot REST API endpoint"""
        self.client.login(username='23cs001', password='student123')
        response = self.client.post(
            '/chatbot/api/ask/',
            data='{"query": "What are the rules for attendance condonation?"}',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])
        self.assertIn('answer', json_data)

    def test_non_admin_cannot_edit_profile(self):
        """Verify student cannot edit details via profile_view"""
        self.client.login(username='23cs001', password='student123')
        response = self.client.post('/profile/', {
            'first_name': 'Hacker',
            'last_name': 'User',
            'email': 'hacked@campus.edu'
        })
        self.student_user.refresh_from_db()
        self.assertEqual(self.student_user.first_name, 'Srikanth')  # Unchanged

    def test_admin_only_can_edit_student_details(self):
        """Verify admin can edit student records and non-admin cannot"""
        # 1. Student attempting admin edit endpoint
        self.client.login(username='23cs001', password='student123')
        resp_unauth = self.client.get(f'/administration/students/{self.student.id}/edit/')
        self.assertEqual(resp_unauth.status_code, 302)

        # 2. Admin successfully editing student record
        self.client.login(username='admin', password='admin123')
        resp_auth = self.client.post(f'/administration/students/{self.student.id}/edit/', {
            'first_name': 'Srikanth (Updated)',
            'last_name': 'Verma',
            'email': 'srikanth.updated@campus.edu',
            'roll_number': '23CS001',
            'department': self.dept.id,
            'year': 2,
            'semester': 3,
            'section': 'A',
            'batch_year': '2023-2027',
            'cgpa': 9.0
        })
        self.assertEqual(resp_auth.status_code, 302)
        self.student.refresh_from_db()
        self.student_user.refresh_from_db()
        self.assertEqual(self.student_user.first_name, 'Srikanth (Updated)')
        self.assertEqual(self.student.cgpa, 9.0)
