from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
from academics.models import Department, Subject
from faculty.models import Faculty
from students.models import Student
from examinations.models import Exam, Marks, MarksSubmissionBatch

class InstitutionalMarksLifecycleTests(TestCase):
    """
    Comprehensive test suite for the complete 5-Stage Institutional Marks Lifecycle:
    Stage 1: Faculty (Enters Internal Mid/Lab Marks -> Submits to HOD)
    Stage 2: HOD (Reviews, Verifies, Returns to Faculty OR Approves & Forwards to Exam Branch)
    Stage 3: Exam Branch Centre (Pulls HOD-verified internals, Enters External SEE Marks, Submits to Admin)
    Stage 4: Admin (Final Verification, Returns to Exam Branch OR Approves & Publishes Live)
    Stage 5: Student (Read-Only Official Declared Grade Card & Result Transcript)
    """

    def setUp(self):
        self.client = Client()
        self.dept_cse = Department.objects.create(name='Computer Science & Engineering', code='CSE')
        self.dept_ece = Department.objects.create(name='Electronics & Communication Engineering', code='ECE')

        # Admin user
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='password123',
            role='ADMIN'
        )

        # HOD CSE user
        self.hod_user = User.objects.create_user(
            username='hod_cse',
            email='hod_cse@test.com',
            password='password123',
            role='HOD',
            first_name='Alan',
            last_name='Turing'
        )
        self.hod_faculty = Faculty.objects.create(
            user=self.hod_user,
            employee_id='FAC_CSE_HOD',
            department=self.dept_cse,
            designation='HOD'
        )

        # HOD ECE user (for department isolation tests)
        self.hod_ece_user = User.objects.create_user(
            username='hod_ece',
            email='hod_ece@test.com',
            password='password123',
            role='HOD',
            first_name='Claude',
            last_name='Shannon'
        )
        self.hod_ece_faculty = Faculty.objects.create(
            user=self.hod_ece_user,
            employee_id='FAC_ECE_HOD',
            department=self.dept_ece,
            designation='HOD'
        )

        # Faculty CSE user
        self.faculty_user = User.objects.create_user(
            username='prof_john',
            email='john@test.com',
            password='password123',
            role='FACULTY',
            first_name='John',
            last_name='Doe'
        )
        self.faculty = Faculty.objects.create(
            user=self.faculty_user,
            employee_id='FAC_CSE_02',
            department=self.dept_cse,
            designation='ASST_PROF'
        )

        # Student CSE user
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
            department=self.dept_cse,
            year=2,
            semester=3
        )

        # Subjects
        self.subj1 = Subject.objects.create(
            code='CS301',
            name='Data Structures and Algorithms',
            department=self.dept_cse,
            semester=3,
            credits=4
        )
        self.subj2 = Subject.objects.create(
            code='CS302',
            name='Database Management Systems',
            department=self.dept_cse,
            semester=3,
            credits=4
        )
        self.faculty.assigned_subjects.set([self.subj1, self.subj2])

        # Exams
        self.mid_exam = Exam.objects.create(
            name='Mid-Term Examination 1',
            exam_type='MID_TERM_1',
            academic_year='2024-2025',
            semester=3,
            max_internal_marks=30,
            max_external_marks=70,
            is_published=False
        )

        self.see_exam = Exam.objects.create(
            name='Semester End Regular Examination',
            exam_type='SEMESTER_END',
            academic_year='2024-2025',
            semester=3,
            max_internal_marks=30,
            max_external_marks=70,
            is_published=False
        )

    def test_complete_5_stage_marks_lifecycle(self):
        """
        Full end-to-end integration test of all 5 stages with corrections:
        1. Faculty enters internal marks -> Draft -> Submit to HOD (Locks)
        2. HOD returns to Faculty with remarks (Unlocks)
        3. Faculty corrects marks -> Resubmits to HOD (Locks)
        4. HOD approves & forwards to Exam Branch
        5. Exam Branch enters External SEE marks & compiles total -> Submits to Admin
        6. Admin returns to Exam Branch for revision
        7. Exam Branch updates external marks -> Resubmits to Admin
        8. Admin verifies, approves & publishes live to students
        9. Student logs in & views official grade card
        10. Admin tests lock / unlock controls
        """

        # ========================================================
        # STAGE 1: FACULTY MARKS ENTRY & SUBMISSION TO HOD
        # ========================================================
        self.client.login(username='prof_john', password='password123')
        
        # 1a. Faculty saves draft
        draft_post = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'save_draft',
            f'internal_{self.student.id}': '25.0',
        }
        res = self.client.post(reverse('faculty:marks'), draft_post)
        self.assertEqual(res.status_code, 302)

        batch = MarksSubmissionBatch.objects.get(subject=self.subj1, exam=self.mid_exam, faculty=self.faculty)
        self.assertEqual(batch.status, 'DRAFT')
        self.assertFalse(batch.is_locked)

        mark = Marks.objects.get(student=self.student, subject=self.subj1, exam=self.mid_exam)
        self.assertEqual(mark.verification_status, 'DRAFT')
        self.assertFalse(mark.is_posted)
        self.assertEqual(mark.internal_marks, 25.0)

        # 1b. Faculty submits to HOD
        submit_hod_post = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'submit_hod',
            f'internal_{self.student.id}': '26.0',
        }
        res2 = self.client.post(reverse('faculty:marks'), submit_hod_post)
        self.assertEqual(res2.status_code, 302)

        batch.refresh_from_db()
        mark.refresh_from_db()
        self.assertEqual(batch.status, 'SUBMITTED_TO_HOD')
        self.assertTrue(batch.is_locked)
        self.assertIsNotNone(batch.submitted_to_hod_at)
        self.assertEqual(mark.verification_status, 'SUBMITTED_TO_HOD')
        self.assertTrue(mark.is_locked)
        self.assertFalse(mark.is_posted)
        self.assertEqual(mark.internal_marks, 26.0)

        # Student CANNOT see submitted marks yet
        self.client.login(username='23cs001', password='password123')
        stud_res = self.client.get(reverse('students:marks'))
        self.assertNotContains(stud_res, '26.0')

        # Faculty is LOCKED from editing
        self.client.login(username='prof_john', password='password123')
        marks_page = self.client.get(f"{reverse('faculty:marks')}?subject={self.subj1.id}&exam={self.mid_exam.id}")
        self.assertFalse(marks_page.context['is_editable'])

        # Unauthorized edit attempt while locked is blocked
        blocked_post = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'save_draft',
            f'internal_{self.student.id}': '30.0',
        }
        res_blocked = self.client.post(reverse('faculty:marks'), blocked_post)
        self.assertEqual(res_blocked.status_code, 302)
        mark.refresh_from_db()
        self.assertEqual(mark.internal_marks, 26.0) # Unchanged!

        # ========================================================
        # STAGE 2: HOD REVIEW & RETURN CORRECTION LOOP
        # ========================================================
        self.client.login(username='hod_cse', password='password123')
        
        # HOD views pending review list
        hod_list_res = self.client.get(reverse('faculty:hod_marks_review_list'))
        self.assertEqual(hod_list_res.status_code, 200)
        self.assertContains(hod_list_res, 'Data Structures and Algorithms')

        # HOD views batch detail
        review_detail_url = reverse('faculty:hod_marks_review_detail', args=[batch.id])
        detail_res = self.client.get(review_detail_url)
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, '26.0')

        # HOD returns batch to Faculty for correction
        return_post = {
            'action': 'return_to_faculty',
            'hod_remarks': 'Please re-verify question 3 rubric marks for 23CS001.'
        }
        ret_res = self.client.post(review_detail_url, return_post)
        self.assertEqual(ret_res.status_code, 302)

        batch.refresh_from_db()
        mark.refresh_from_db()
        self.assertEqual(batch.status, 'RETURNED_BY_HOD')
        self.assertFalse(batch.is_locked) # Unlocked for correction!
        self.assertEqual(batch.hod_remarks, 'Please re-verify question 3 rubric marks for 23CS001.')
        self.assertEqual(mark.verification_status, 'RETURNED_BY_HOD')
        self.assertFalse(mark.is_locked)

        # Faculty logs in, sees HOD remarks, modifies mark to 28.0 and resubmits to HOD
        self.client.login(username='prof_john', password='password123')
        fac_res = self.client.get(f"{reverse('faculty:marks')}?subject={self.subj1.id}&exam={self.mid_exam.id}")
        self.assertEqual(fac_res.status_code, 200)
        self.assertTrue(fac_res.context['is_editable'])
        self.assertContains(fac_res, 'Returned by HOD for Correction')
        self.assertContains(fac_res, 'Please re-verify question 3 rubric marks for 23CS001.')

        resubmit_post = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'submit_hod',
            f'internal_{self.student.id}': '28.0',
        }
        self.client.post(reverse('faculty:marks'), resubmit_post)
        batch.refresh_from_db()
        mark.refresh_from_db()
        self.assertEqual(batch.status, 'SUBMITTED_TO_HOD')
        self.assertEqual(mark.internal_marks, 28.0)
        self.assertTrue(batch.is_locked)

        # HOD approves & forwards to Exam Branch
        self.client.login(username='hod_cse', password='password123')
        approve_post = {
            'action': 'approve_and_forward',
            'hod_remarks': 'Verified against answer scripts. Approved for Exam Branch.',
            f'internal_{self.student.id}': '28.0'
        }
        self.client.post(review_detail_url, approve_post)
        batch.refresh_from_db()
        mark.refresh_from_db()
        self.assertEqual(batch.status, 'APPROVED_BY_HOD')
        self.assertEqual(batch.hod_reviewer, self.hod_user)
        self.assertEqual(mark.verification_status, 'APPROVED_BY_HOD')
        self.assertEqual(mark.approved_by_hod, self.hod_user)

        # ========================================================
        # STAGE 3: EXAM BRANCH CENTRE ENTRY & SUBMIT TO ADMIN
        # ========================================================
        self.client.login(username='admin_test', password='password123')
        exam_branch_url = reverse('administration:exam_branch_entry')
        
        # Load entry page - verify pre-filled internal mark is 28.0
        eb_get = self.client.get(f"{exam_branch_url}?department={self.dept_cse.id}&exam={self.see_exam.id}&subject={self.subj1.id}")
        self.assertEqual(eb_get.status_code, 200)
        self.assertEqual(eb_get.context['students_data'][0]['prefilled_internal'], 28.0)

        # Exam branch enters external marks 62.0 and submits to Admin
        eb_post = {
            'department_id': self.dept_cse.id,
            'exam_id': self.see_exam.id,
            'subject_id': self.subj1.id,
            'action': 'submit_to_admin',
            'exam_branch_remarks': 'Double-blind evaluated and compiled by Exam Branch',
            f'internal_{self.student.id}': '28.0',
            f'external_{self.student.id}': '62.0'
        }
        res_eb = self.client.post(exam_branch_url, eb_post)
        self.assertEqual(res_eb.status_code, 302)

        see_batch = MarksSubmissionBatch.objects.get(subject=self.subj1, exam=self.see_exam)
        see_mark = Marks.objects.get(student=self.student, subject=self.subj1, exam=self.see_exam)
        self.assertEqual(see_batch.status, 'SUBMITTED_TO_ADMIN')
        self.assertEqual(see_batch.exam_branch_reviewer, self.admin_user)
        self.assertEqual(see_mark.verification_status, 'SUBMITTED_TO_ADMIN')
        self.assertEqual(see_mark.internal_marks, 28.0)
        self.assertEqual(see_mark.external_marks, 62.0)
        self.assertEqual(see_mark.total_marks, 90.0)
        self.assertEqual(see_mark.grade, 'O')
        self.assertFalse(see_mark.is_posted) # Still hidden from student!

        # ========================================================
        # STAGE 4: ADMIN REVIEW, RETURN LOOP & FINAL PUBLISHING
        # ========================================================
        admin_review_url = reverse('administration:review_batch', args=[see_batch.id])
        
        # 4a. Admin returns to Exam Branch for correction
        admin_ret_post = {
            'action': 'return_to_exam_branch',
            'admin_remarks': 'Re-totaling requested for external SEE question 4.'
        }
        self.client.post(admin_review_url, admin_ret_post)
        see_batch.refresh_from_db()
        see_mark.refresh_from_db()
        self.assertEqual(see_batch.status, 'RETURNED_BY_ADMIN')
        self.assertEqual(see_mark.verification_status, 'RETURNED_BY_ADMIN')
        self.assertFalse(see_batch.is_locked)

        # 4b. Exam Branch revises external mark to 64.0 and resubmits to Admin
        eb_repost = {
            'department_id': self.dept_cse.id,
            'exam_id': self.see_exam.id,
            'subject_id': self.subj1.id,
            'action': 'submit_to_admin',
            'exam_branch_remarks': 'Re-totaling confirmed: +2 marks on Q4',
            f'internal_{self.student.id}': '28.0',
            f'external_{self.student.id}': '64.0'
        }
        self.client.post(exam_branch_url, eb_repost)
        see_batch.refresh_from_db()
        see_mark.refresh_from_db()
        self.assertEqual(see_batch.status, 'SUBMITTED_TO_ADMIN')
        self.assertEqual(see_mark.external_marks, 64.0)
        self.assertEqual(see_mark.total_marks, 92.0)

        # 4c. Admin Approves and Officially Publishes live to students
        publish_post = {
            'action': 'approve_and_publish',
            'admin_remarks': 'Officially Approved and Declared by Controller of Examinations',
            f'internal_{self.student.id}': '28.0',
            f'external_{self.student.id}': '64.0'
        }
        res_pub = self.client.post(admin_review_url, publish_post)
        self.assertEqual(res_pub.status_code, 302)

        see_batch.refresh_from_db()
        see_mark.refresh_from_db()
        self.see_exam.refresh_from_db()
        self.assertEqual(see_batch.status, 'APPROVED_AND_PUBLISHED')
        self.assertTrue(see_batch.is_locked)
        self.assertEqual(see_mark.verification_status, 'APPROVED_AND_PUBLISHED')
        self.assertTrue(see_mark.is_posted)
        self.assertTrue(see_mark.is_locked)
        self.assertTrue(self.see_exam.is_published)

        # ========================================================
        # STAGE 5: STUDENT READ-ONLY GRADE CARD VERIFICATION
        # ========================================================
        self.client.login(username='23cs001', password='password123')
        stud_results_res = self.client.get(reverse('students:results'))
        self.assertEqual(stud_results_res.status_code, 200)
        self.assertContains(stud_results_res, 'Semester End Regular Examination')
        self.assertContains(stud_results_res, 'Data Structures and Algorithms')
        self.assertContains(stud_results_res, '92.0')
        self.assertContains(stud_results_res, 'O')

        # Admin Lock / Unlock toggles
        self.client.login(username='admin_test', password='password123')
        toggle_res = self.client.post(admin_review_url, {'action': 'toggle_lock'})
        self.assertEqual(toggle_res.status_code, 302)
        see_batch.refresh_from_db()
        self.assertFalse(see_batch.is_locked)

        # Toggle back to locked
        self.client.post(admin_review_url, {'action': 'toggle_lock'})
        see_batch.refresh_from_db()
        self.assertTrue(see_batch.is_locked)

    def test_faculty_strictly_restricted_from_see_exams(self):
        """Faculty cannot view or post marks to Semester End Regular (SEE) exams."""
        self.client.login(username='prof_john', password='password123')
        
        # SEE exam is excluded from dropdown
        res = self.client.get(reverse('faculty:marks'))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'Semester End Regular Examination')
        self.assertContains(res, 'Mid-Term Examination 1')

        # Direct GET with SEE exam is rejected and redirects
        see_get_res = self.client.get(f"{reverse('faculty:marks')}?subject={self.subj1.id}&exam={self.see_exam.id}")
        self.assertEqual(see_get_res.status_code, 302)

        # Direct POST with SEE exam is rejected
        post_data = {
            'subject_id': self.subj1.id,
            'exam_id': self.see_exam.id,
            'action': 'submit_hod',
            f'internal_{self.student.id}': '25.0',
        }
        see_post_res = self.client.post(reverse('faculty:marks'), post_data)
        self.assertEqual(see_post_res.status_code, 302)

    def test_hod_department_isolation(self):
        """HOD of ECE cannot review or modify batches belonging to CSE department."""
        # Create a CSE batch
        batch = MarksSubmissionBatch.objects.create(
            subject=self.subj1,
            exam=self.mid_exam,
            faculty=self.faculty,
            status='SUBMITTED_TO_HOD'
        )

        # ECE HOD logs in and attempts to access CSE batch detail
        self.client.login(username='hod_ece', password='password123')
        detail_url = reverse('faculty:hod_marks_review_detail', args=[batch.id])
        res = self.client.get(detail_url)
        self.assertEqual(res.status_code, 302) # Redirected with error message

    def test_admin_results_page_rendering_with_various_batch_states(self):
        """Verify /administration/results/ renders cleanly without template variable lookup errors."""
        # Create batches in various states with null and populated fields
        MarksSubmissionBatch.objects.create(
            subject=self.subj1,
            exam=self.mid_exam,
            faculty=self.faculty,
            status='DRAFT'
        )
        MarksSubmissionBatch.objects.create(
            subject=self.subj2,
            exam=self.mid_exam,
            faculty=self.faculty,
            status='SUBMITTED_TO_HOD',
            submitted_to_hod_at=timezone.now()
        )
        MarksSubmissionBatch.objects.create(
            subject=self.subj1,
            exam=self.see_exam,
            faculty=self.faculty,
            status='SUBMITTED_TO_ADMIN',
            hod_reviewer=self.hod_user,
            hod_reviewed_at=timezone.now()
        )

        self.client.login(username='admin_test', password='password123')
        res = self.client.get(reverse('administration:results_management'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Academic Examinations & Declaration Telemetry')
        self.assertContains(res, 'Data Structures and Algorithms')

    def test_faculty_download_marks_template(self):
        """Faculty can download a CSV roster template with student roll numbers."""
        self.client.login(username='prof_john', password='password123')
        url = reverse('faculty:download_marks_template', args=[self.subj1.id, self.mid_exam.id])
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'text/csv')
        self.assertIn('attachment;', res['Content-Disposition'])
        content = res.content.decode('utf-8')
        self.assertIn('roll_number,student_name,internal_marks_max_30', content)
        self.assertIn('23CS001', content)
        self.assertIn('Srikanth Verma', content)

    def test_faculty_upload_mid_marks_csv(self):
        """Faculty can bulk upload mid marks via CSV file."""
        self.client.login(username='prof_john', password='password123')
        
        csv_data = b"roll_number,student_name,internal_marks\n23CS001,Srikanth Verma,28.5\n"
        csv_file = SimpleUploadedFile("marks.csv", csv_data, content_type="text/csv")
        
        post_data = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'save_draft',
            'csv_file': csv_file
        }
        
        upload_url = reverse('faculty:upload_mid_marks_csv')
        res = self.client.post(upload_url, post_data)
        self.assertEqual(res.status_code, 302)
        
        # Verify mark record was created/updated
        mark = Marks.objects.get(student=self.student, subject=self.subj1, exam=self.mid_exam)
        self.assertEqual(mark.internal_marks, 28.5)
        self.assertEqual(mark.verification_status, 'DRAFT')
        self.assertFalse(mark.is_locked)

    def test_faculty_upload_mid_marks_csv_and_submit_to_hod(self):
        """Faculty can upload CSV and immediately submit to HOD in one step."""
        self.client.login(username='prof_john', password='password123')
        
        csv_data = b"roll_number,student_name,internal_marks\n23CS001,Srikanth Verma,29.0\n"
        csv_file = SimpleUploadedFile("marks.csv", csv_data, content_type="text/csv")
        
        post_data = {
            'subject_id': self.subj1.id,
            'exam_id': self.mid_exam.id,
            'action': 'submit_hod',
            'csv_file': csv_file
        }
        
        res = self.client.post(reverse('faculty:upload_mid_marks_csv'), post_data)
        self.assertEqual(res.status_code, 302)
        
        batch = MarksSubmissionBatch.objects.get(subject=self.subj1, exam=self.mid_exam, faculty=self.faculty)
        mark = Marks.objects.get(student=self.student, subject=self.subj1, exam=self.mid_exam)
        self.assertEqual(batch.status, 'SUBMITTED_TO_HOD')
        self.assertTrue(batch.is_locked)
        self.assertEqual(mark.internal_marks, 29.0)
        self.assertEqual(mark.verification_status, 'SUBMITTED_TO_HOD')
        self.assertTrue(mark.is_locked)
