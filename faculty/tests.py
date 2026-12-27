from django.test import TestCase, Client
from accounts.models import User
from academics.models import Department, Subject, Timetable
from faculty.models import Faculty
from students.models import Student
from attendance.models import Attendance
from examinations.models import Exam, Marks
from datetime import date

class AcademicWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='Computer Science & Engineering', code='CSE')
        
        # Faculty
        self.fac_user = User.objects.create_user(
            username='prof_test',
            password='faculty123',
            role='FACULTY',
            first_name='Professor',
            last_name='Tester'
        )
        self.faculty = Faculty.objects.create(
            user=self.fac_user,
            employee_id='FAC001',
            department=self.dept,
            designation='ASST_PROF'
        )

        # Subject
        self.subj = Subject.objects.create(
            code='CS301',
            name='Data Structures',
            department=self.dept,
            semester=3,
            credits=4
        )
        self.faculty.assigned_subjects.add(self.subj)

        # Student
        self.stud_user = User.objects.create_user(
            username='23cs001',
            password='student123',
            role='STUDENT',
            first_name='Srikanth',
            last_name='Verma'
        )
        self.student = Student.objects.create(
            user=self.stud_user,
            roll_number='23CS001',
            department=self.dept,
            year=2,
            semester=3,
            section='A',
            cgpa=8.8
        )

    def test_attendance_marking_by_faculty(self):
        """Verify faculty can mark daily attendance"""
        self.client.login(username='prof_test', password='faculty123')
        response = self.client.post('/faculty/attendance/', {
            'subject_id': self.subj.id,
            'attendance_date': '2024-10-10',
            f'status_{self.student.id}': 'PRESENT'
        })
        self.assertEqual(response.status_code, 302)
        record = Attendance.objects.filter(student=self.student, subject=self.subj).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.status, 'PRESENT')

    def test_faculty_student_roster_and_enrollment(self):
        """Verify faculty can view department student roster and enroll a new student"""
        self.client.login(username='prof_test', password='faculty123')
        # View roster
        response = self.client.get('/faculty/students/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '23CS001')

        # Enroll new student into department
        response = self.client.post('/faculty/students/', {
            'first_name': 'Deepak',
            'last_name': 'Kumar',
            'roll_number': '23CS050',
            'username': '23cs050',
            'email': 'deepak.23cs@campus.edu',
            'password': 'student123',
            'year': 2,
            'semester': 3,
            'section': 'A',
            'batch_year': '2023-2027',
            'cgpa': 8.6
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(roll_number='23CS050', department=self.dept).exists())
        self.assertTrue(User.objects.filter(username='23cs050').exists())
