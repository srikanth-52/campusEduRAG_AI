from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from academics.models import Department
from students.models import Student
from faculty.models import Faculty
from communication.models import Message

class CommunicationWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='Computer Science & Engineering', code='CSE')

        # Admin
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='password123',
            role='ADMIN'
        )

        # HOD
        self.hod_user = User.objects.create_user(
            username='hod_test',
            email='hod@test.com',
            password='password123',
            role='HOD',
            first_name='Dr. Robert',
            last_name='HOD'
        )
        self.hod_faculty = Faculty.objects.create(
            user=self.hod_user,
            employee_id='FAC_HOD',
            department=self.dept,
            designation='HOD'
        )
        self.dept.hod = self.hod_faculty
        self.dept.save()

        # Faculty
        self.fac_user = User.objects.create_user(
            username='fac_test',
            email='fac@test.com',
            password='password123',
            role='FACULTY',
            first_name='Prof. John',
            last_name='Tester'
        )
        self.faculty = Faculty.objects.create(
            user=self.fac_user,
            employee_id='FAC_01',
            department=self.dept,
            designation='ASST_PROF'
        )

        # Student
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

    def test_student_to_admin_message(self):
        """Student sending grievance / support query to Admin"""
        self.client.login(username='23cs001', password='password123')
        url = reverse('communication:compose')
        response = self.client.post(url, {
            'recipient_user': str(self.admin_user.id),
            'category': 'GRIEVANCE',
            'subject': 'Fee Receipt Verification Issue',
            'body': 'Dear Admin, I have paid the semester fee but the receipt shows pending status. Please verify.'
        })
        self.assertEqual(response.status_code, 302)
        msg = Message.objects.filter(sender=self.stud_user, recipient=self.admin_user).first()
        self.assertIsNotNone(msg)
        self.assertEqual(msg.category, 'GRIEVANCE')
        self.assertEqual(msg.subject, 'Fee Receipt Verification Issue')
        self.assertFalse(msg.is_read)

    def test_faculty_to_hod_message(self):
        """Faculty sending departmental message to HOD"""
        self.client.login(username='fac_test', password='password123')
        url = reverse('communication:compose')
        response = self.client.post(url, {
            'recipient_user': str(self.hod_user.id),
            'category': 'ACADEMIC',
            'subject': 'DBMS Unit 3 Lab Schedule Adjust',
            'body': 'Dr. Robert, requesting to shift Friday DBMS Lab to LH-304.'
        })
        self.assertEqual(response.status_code, 302)
        msg = Message.objects.filter(sender=self.fac_user, recipient=self.hod_user).first()
        self.assertIsNotNone(msg)
        self.assertEqual(msg.subject, 'DBMS Unit 3 Lab Schedule Adjust')

    def test_hod_to_student_message(self):
        """HOD sending advisory / warning to Student"""
        self.client.login(username='hod_test', password='password123')
        url = reverse('communication:compose')
        response = self.client.post(url, {
            'recipient_user': str(self.stud_user.id),
            'category': 'HOD_CIRCULAR',
            'subject': 'Semester 3 Project Registration Deadline',
            'body': 'Dear Srikanth, please finalize your minor project team by Friday.'
        })
        self.assertEqual(response.status_code, 302)
        msg = Message.objects.filter(sender=self.hod_user, recipient=self.stud_user).first()
        self.assertIsNotNone(msg)
        self.assertEqual(msg.category, 'HOD_CIRCULAR')

    def test_message_detail_and_reply_thread(self):
        """Test reading a message (marks as read) and sending a reply thread"""
        # Create message from Student to Faculty
        msg = Message.objects.create(
            sender=self.stud_user,
            recipient=self.fac_user,
            recipient_role='FACULTY',
            category='ACADEMIC',
            subject='Doubt in Graph Algorithms',
            body='Prof John, could you explain Prim vs Kruskal?'
        )

        # Faculty logs in and views message
        self.client.login(username='fac_test', password='password123')
        detail_url = reverse('communication:detail', args=[msg.id])
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)

        # Verify marked as read
        msg.refresh_from_db()
        self.assertTrue(msg.is_read)

        # Faculty replies
        reply_response = self.client.post(detail_url, {
            'body': 'Sure Srikanth, visit my office at 3 PM today.'
        })
        self.assertEqual(reply_response.status_code, 302)
        reply = Message.objects.filter(parent_message=msg).first()
        self.assertIsNotNone(reply)
        self.assertEqual(reply.sender, self.fac_user)
        self.assertEqual(reply.recipient, self.stud_user)

    def test_multi_turn_reply_and_reply_back(self):
        """Test multi-turn back-and-forth conversation (Student -> Admin -> Student reply back -> Admin reply back)"""
        # 1. Student sends initial message to Admin
        self.client.login(username='23cs001', password='password123')
        compose_url = reverse('communication:compose')
        self.client.post(compose_url, {
            'recipient_user': str(self.admin_user.id),
            'category': 'ADMIN_SUPPORT',
            'subject': 'Bus Pass Renewal Inquiry',
            'body': 'Admin Sir, what is the procedure to renew route 12 bus pass?'
        })
        root_msg = Message.objects.filter(sender=self.stud_user, recipient=self.admin_user).first()
        self.assertIsNotNone(root_msg)

        # 2. Admin logs in, checks inbox, views message and replies
        self.client.login(username='admin_test', password='password123')
        inbox_res = self.client.get(reverse('communication:inbox'))
        self.assertEqual(inbox_res.status_code, 200)
        self.assertEqual(len(inbox_res.context['enriched_threads']), 1)

        detail_url = reverse('communication:detail', args=[root_msg.id])
        self.client.post(detail_url, {
            'body': 'Please submit Form B along with 2 photos at Counter 4.'
        })
        reply_1 = Message.objects.filter(parent_message=root_msg, sender=self.admin_user).first()
        self.assertIsNotNone(reply_1)
        self.assertEqual(reply_1.recipient, self.stud_user)

        # 3. Student logs in, checks inbox -> thread is visible with Admin reply!
        self.client.login(username='23cs001', password='password123')
        student_inbox = self.client.get(reverse('communication:inbox'))
        self.assertEqual(student_inbox.status_code, 200)
        self.assertEqual(len(student_inbox.context['enriched_threads']), 1)
        self.assertTrue(student_inbox.context['enriched_threads'][0]['has_unread'])

        # 4. Student views detail and sends Reply Back (turn 3)
        self.client.get(detail_url)
        self.client.post(detail_url, {
            'body': 'Thank you sir, can I submit the fees online?'
        })
        reply_2 = Message.objects.filter(parent_message=root_msg, sender=self.stud_user).first()
        self.assertIsNotNone(reply_2)
        self.assertEqual(reply_2.recipient, self.admin_user)

        # 5. Admin logs in, checks inbox -> thread has student reply back!
        self.client.login(username='admin_test', password='password123')
        admin_inbox_2 = self.client.get(reverse('communication:inbox'))
        self.assertEqual(len(admin_inbox_2.context['enriched_threads']), 1)
        self.assertTrue(admin_inbox_2.context['enriched_threads'][0]['has_unread'])

        # 6. Admin views thread -> all 3 messages (1 original + 2 replies) present
        detail_res = self.client.get(detail_url)
        self.assertEqual(detail_res.context['total_count'], 3)
        self.assertEqual(len(detail_res.context['replies']), 2)
