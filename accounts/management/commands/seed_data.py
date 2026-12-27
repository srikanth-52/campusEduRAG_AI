import os
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils import timezone
from accounts.models import User
from academics.models import Department, Course, Subject, Timetable
from faculty.models import Faculty
from students.models import Student
from attendance.models import Attendance
from examinations.models import Exam, Marks, MarksSubmissionBatch
from notices.models import Notice
from documents.models import CollegeDocument
from documents.document_processor import process_and_index_document
from decimal import Decimal
from communication.models import Message
from fees.models import FeeStructure, StudentFee, FeePayment, FeeCategory, FeeStatus
from rag.vector_store import get_vector_store

class Command(BaseCommand):
    help = 'Seeds database with demo departments, faculty, students, timetables, attendance, notices, and RAG knowledge base.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting comprehensive data seeding..."))

        # 1. Superuser / Admin
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@campus.edu',
                'first_name': 'College',
                'last_name': 'Administration',
                'role': 'ADMIN',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created or not admin_user.check_password('admin123'):
            admin_user.set_password('admin123')
            admin_user.role = 'ADMIN'
            admin_user.save()
        self.stdout.write(self.style.SUCCESS("[OK] Admin user created: admin / admin123"))

        # 2. Departments
        cse_dept, _ = Department.objects.get_or_create(
            code='CSE',
            defaults={
                'name': 'Computer Science & Engineering',
                'description': 'Department of Computer Science & Engineering focusing on Artificial Intelligence, Data Science, Software Engineering and Systems.',
                'established_year': 2002
            }
        )
        ece_dept, _ = Department.objects.get_or_create(
            code='ECE',
            defaults={
                'name': 'Electronics & Communication Engineering',
                'description': 'Department of Electronics & Communication Engineering specializing in VLSI, Signal Processing and Embedded IoT.',
                'established_year': 2002
            }
        )
        it_dept, _ = Department.objects.get_or_create(
            code='IT',
            defaults={
                'name': 'Information Technology',
                'description': 'Department of Information Technology focusing on Cloud Computing, Full-Stack Development and Cyber Security.',
                'established_year': 2005
            }
        )
        mech_dept, _ = Department.objects.get_or_create(
            code='MECH',
            defaults={
                'name': 'Mechanical Engineering',
                'description': 'Department of Mechanical Engineering with focus on Robotics, Thermal Systems and CAD/CAM.',
                'established_year': 2000
            }
        )
        self.stdout.write(self.style.SUCCESS("[OK] Departments initialized (CSE, ECE, IT, MECH)"))

        # 3. Courses
        btech_cse, _ = Course.objects.get_or_create(
            department=cse_dept,
            name='B.Tech in Computer Science & Engineering',
            defaults={'degree_type': 'BTECH', 'duration_years': 4, 'total_semesters': 8}
        )
        btech_ece, _ = Course.objects.get_or_create(
            department=ece_dept,
            name='B.Tech in Electronics & Communication',
            defaults={'degree_type': 'BTECH', 'duration_years': 4, 'total_semesters': 8}
        )

        # 4. Subjects (CSE & ECE Sem 3)
        subj_dsa, _ = Subject.objects.get_or_create(
            code='CS301',
            defaults={
                'name': 'Data Structures and Algorithms',
                'department': cse_dept,
                'semester': 3,
                'credits': 4,
                'syllabus_description': 'Arrays, Linked Lists, Stacks, Queues, Binary Trees, AVL Trees, Graphs, Sorting & Searching Algorithms, Dynamic Programming.'
            }
        )
        subj_dbms, _ = Subject.objects.get_or_create(
            code='CS302',
            defaults={
                'name': 'Database Management Systems',
                'department': cse_dept,
                'semester': 3,
                'credits': 4,
                'syllabus_description': 'Relational Data Model, ER Diagrams, SQL Queries, Normalization (1NF to BCNF), Transaction Processing, Concurrency Control, Indexing and B+ Trees.'
            }
        )
        subj_coa, _ = Subject.objects.get_or_create(
            code='CS303',
            defaults={
                'name': 'Computer Organization and Architecture',
                'department': cse_dept,
                'semester': 3,
                'credits': 3,
                'syllabus_description': 'Instruction Set Architecture, Memory Hierarchy, Cache Memory, Pipelining, I/O Interfacing, Control Unit Design.'
            }
        )
        subj_java, _ = Subject.objects.get_or_create(
            code='CS304',
            defaults={
                'name': 'Object-Oriented Programming with Java',
                'department': cse_dept,
                'semester': 3,
                'credits': 3,
                'syllabus_description': 'OOP Concepts, Classes & Objects, Inheritance, Polymorphism, Exception Handling, Multithreading, Java Collections Framework, JDBC.'
            }
        )
        subj_discrete, _ = Subject.objects.get_or_create(
            code='CS305',
            defaults={
                'name': 'Discrete Mathematics',
                'department': cse_dept,
                'semester': 3,
                'credits': 3,
                'syllabus_description': 'Set Theory, Relations, Functions, Propositional Logic, Graph Theory, Combinatorics, Recurrence Relations.'
            }
        )
        subj_dbms_lab, _ = Subject.objects.get_or_create(
            code='CS306',
            defaults={
                'name': 'Database Management Systems Lab',
                'department': cse_dept,
                'semester': 3,
                'credits': 2,
                'syllabus_description': 'Practical SQL DDL/DML, Complex Joins, Views, Triggers, Stored Procedures, PL/SQL and Database Connectivity.'
            }
        )

        # ECE Subjects
        subj_edc, _ = Subject.objects.get_or_create(
            code='EC301',
            defaults={
                'name': 'Electronic Devices and Circuits',
                'department': ece_dept,
                'semester': 3,
                'credits': 4,
                'syllabus_description': 'Semiconductor Physics, Diodes, BJT, MOSFET amplifiers, Frequency Response and Feedback.'
            }
        )
        subj_dsd, _ = Subject.objects.get_or_create(
            code='EC302',
            defaults={
                'name': 'Digital System Design',
                'department': ece_dept,
                'semester': 3,
                'credits': 4,
                'syllabus_description': 'Combinational Logic, Sequential Circuits, Finite State Machines, Verilog HDL modeling.'
            }
        )
        subj_signals, _ = Subject.objects.get_or_create(
            code='EC303',
            defaults={
                'name': 'Signals and Systems',
                'department': ece_dept,
                'semester': 3,
                'credits': 3,
                'syllabus_description': 'Continuous and Discrete Time Signals, LTI Systems, Fourier Series, Fourier Transform, Laplace & Z-Transform.'
            }
        )
        self.stdout.write(self.style.SUCCESS("[OK] Academic subjects created for CSE & ECE Semester 3"))

        # 5. Faculty Members
        # HOD CSE
        hod_user, _ = User.objects.get_or_create(
            username='faculty_hod',
            defaults={
                'email': 'hod.cse@campus.edu',
                'first_name': 'Dr. Robert',
                'last_name': 'Vance',
                'role': 'HOD'
            }
        )
        hod_user.set_password('faculty123')
        hod_user.role = 'HOD'
        hod_user.save()

        fac_hod, _ = Faculty.objects.get_or_create(
            user=hod_user,
            defaults={
                'employee_id': 'FAC_CSE_01',
                'department': cse_dept,
                'designation': 'HOD',
                'qualification': 'Ph.D in Artificial Intelligence (IIT Bombay)',
                'specialization': 'Machine Learning, Deep Learning, Cloud Architecture'
            }
        )
        fac_hod.assigned_subjects.set([subj_dsa, subj_coa])
        cse_dept.hod = fac_hod
        cse_dept.save()

        # Prof John Doe (Assistant Professor - DBMS & Java)
        john_user, _ = User.objects.get_or_create(
            username='prof_john',
            defaults={
                'email': 'john.doe@campus.edu',
                'first_name': 'Prof. John',
                'last_name': 'Doe',
                'role': 'FACULTY'
            }
        )
        john_user.set_password('faculty123')
        john_user.role = 'FACULTY'
        john_user.save()

        fac_john, _ = Faculty.objects.get_or_create(
            user=john_user,
            defaults={
                'employee_id': 'FAC_CSE_02',
                'department': cse_dept,
                'designation': 'ASST_PROF',
                'qualification': 'M.Tech in Software Engineering, Ph.D Scholar',
                'specialization': 'Database Management, Distributed Databases, Web Systems'
            }
        )
        fac_john.assigned_subjects.set([subj_dbms, subj_java, subj_dbms_lab])

        # Dr Sarah Jenkins (ECE Faculty)
        sarah_user, _ = User.objects.get_or_create(
            username='dr_sarah',
            defaults={
                'email': 'sarah.jenkins@campus.edu',
                'first_name': 'Dr. Sarah',
                'last_name': 'Jenkins',
                'role': 'FACULTY'
            }
        )
        sarah_user.set_password('faculty123')
        sarah_user.role = 'FACULTY'
        sarah_user.save()

        fac_sarah, _ = Faculty.objects.get_or_create(
            user=sarah_user,
            defaults={
                'employee_id': 'FAC_ECE_01',
                'department': ece_dept,
                'designation': 'ASSOC_PROF',
                'qualification': 'Ph.D in Microelectronics & VLSI',
                'specialization': 'Embedded Systems, IoT, Semiconductor Devices'
            }
        )
        fac_sarah.assigned_subjects.set([subj_edc, subj_dsd, subj_signals])
        self.stdout.write(self.style.SUCCESS("[OK] Faculty accounts seeded (faculty_hod, prof_john, dr_sarah / faculty123)"))

        # 6. Students
        students_roster_data = [
            # CSE Students (Semester 3)
            ('23cs001', 'Srikanth', 'Verma', 'srikanth.23cs@campus.edu', '23CS001', cse_dept, 2, 3, 'A', '2023-2027', 8.8, 'R. K. Verma', '+91 9848012345'),
            ('23cs002', 'Ananya', 'Sharma', 'ananya.23cs@campus.edu', '23CS002', cse_dept, 2, 3, 'A', '2023-2027', 9.2, 'Dr. S. K. Sharma', '+91 9848054321'),
            ('23cs003', 'Kavya', 'Madhavan', 'kavya.23cs@campus.edu', '23CS003', cse_dept, 2, 3, 'A', '2023-2027', 8.4, 'M. Madhavan', '+91 9848077889'),
            ('23cs004', 'Rohan', 'Mehta', 'rohan.23cs@campus.edu', '23CS004', cse_dept, 2, 3, 'A', '2023-2027', 7.9, 'Vikram Mehta', '+91 9848066554'),
            ('23cs005', 'Sneha', 'Patel', 'sneha.23cs@campus.edu', '23CS005', cse_dept, 2, 3, 'A', '2023-2027', 9.0, 'Harish Patel', '+91 9848033221'),
            ('23cs006', 'Aditya', 'Varma', 'aditya.23cs@campus.edu', '23CS006', cse_dept, 2, 3, 'B', '2023-2027', 7.3, 'N. K. Varma', '+91 9848022110'),
            
            # ECE Students (Semester 3)
            ('23ec001', 'Rahul', 'Reddy', 'rahul.23ec@campus.edu', '23EC001', ece_dept, 2, 3, 'A', '2023-2027', 8.4, 'K. V. Reddy', '+91 9848099887'),
            ('23ec002', 'Divya', 'Nair', 'divya.23ec@campus.edu', '23EC002', ece_dept, 2, 3, 'A', '2023-2027', 8.9, 'G. Nair', '+91 9848088776'),
            ('23ec003', 'Siddharth', 'Joshi', 'siddharth.23ec@campus.edu', '23EC003', ece_dept, 2, 3, 'A', '2023-2027', 7.6, 'P. Joshi', '+91 9848044332'),

            # IT & MECH Students
            ('23it001', 'Varsha', 'Prakash', 'varsha.23it@campus.edu', '23IT001', it_dept, 1, 1, 'A', '2024-2028', 8.5, 'Prakash Rao', '+91 9848011223'),
            ('23mech001', 'Thriveni', 'N', 'thriveni.23mech@campus.edu', '23MECH001', mech_dept, 1, 1, 'A', '2024-2028', 8.1, 'Narasimha N', '+91 9848099001'),
        ]

        created_students = {}
        for uname, fname, lname, email, roll, dept, yr, sem, sec, batch, cgpa, parent, p_phone in students_roster_data:
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': email,
                    'first_name': fname,
                    'last_name': lname,
                    'role': 'STUDENT',
                }
            )
            u.set_password('student123')
            u.role = 'STUDENT'
            u.save()

            st, _ = Student.objects.update_or_create(
                roll_number=roll,
                defaults={
                    'user': u,
                    'department': dept,
                    'year': yr,
                    'semester': sem,
                    'section': sec,
                    'batch_year': batch,
                    'cgpa': cgpa,
                    'parent_name': parent,
                    'parent_phone': p_phone,
                    'address': f"Hyderabad, Telangana"
                }
            )
            created_students[roll] = st

        self.stdout.write(self.style.SUCCESS(f"[OK] {len(created_students)} Students seeded across departments (password: student123)"))

        # 7. Timetables (Weekly Matrix for CSE Sem 3 Sec A)
        schedule_entries = [
            ('MON', subj_dsa, fac_hod, '09:00', '10:00', 'LH-201'),
            ('MON', subj_dbms, fac_john, '10:00', '11:00', 'LH-201'),
            ('MON', subj_coa, fac_hod, '11:15', '12:15', 'LH-201'),
            ('MON', subj_java, fac_john, '13:15', '14:15', 'LH-201'),
            ('MON', subj_dbms_lab, fac_john, '14:15', '16:15', 'LAB-304'),

            ('TUE', subj_discrete, fac_hod, '09:00', '10:00', 'LH-201'),
            ('TUE', subj_java, fac_john, '10:00', '11:00', 'LH-201'),
            ('TUE', subj_dsa, fac_hod, '11:15', '12:15', 'LH-201'),
            ('TUE', subj_dbms, fac_john, '13:15', '14:15', 'LH-201'),

            ('WED', subj_coa, fac_hod, '09:00', '10:00', 'LH-201'),
            ('WED', subj_dsa, fac_hod, '10:00', '11:00', 'LH-201'),
            ('WED', subj_discrete, fac_hod, '11:15', '12:15', 'LH-201'),
            ('WED', subj_dbms_lab, fac_john, '13:15', '15:15', 'LAB-304'),

            ('THU', subj_dbms, fac_john, '09:00', '10:00', 'LH-201'),
            ('THU', subj_java, fac_john, '10:00', '11:00', 'LH-201'),
            ('THU', subj_coa, fac_hod, '11:15', '12:15', 'LH-201'),
            ('THU', subj_discrete, fac_hod, '13:15', '14:15', 'LH-201'),

            ('FRI', subj_dsa, fac_hod, '09:00', '10:00', 'LH-201'),
            ('FRI', subj_dbms, fac_john, '10:00', '11:00', 'LH-201'),
            ('FRI', subj_java, fac_john, '11:15', '12:15', 'LH-201'),
            ('FRI', subj_coa, fac_hod, '13:15', '14:15', 'LH-201'),

            ('SAT', subj_discrete, fac_hod, '09:00', '10:00', 'LH-201'),
            ('SAT', subj_dsa, fac_hod, '10:00', '11:00', 'LH-201'),
        ]

        for day, subj, fac, st, et, room in schedule_entries:
            Timetable.objects.get_or_create(
                department=cse_dept,
                semester=3,
                section='A',
                day_of_week=day,
                subject=subj,
                defaults={
                    'faculty': fac,
                    'start_time': st,
                    'end_time': et,
                    'room_number': room
                }
            )
        self.stdout.write(self.style.SUCCESS("[OK] Weekly Timetable initialized for CSE 3-A"))

        # 8. Attendance Generation (Past 15 days)
        today = date.today()
        cse_subjects = [subj_dsa, subj_dbms, subj_coa, subj_java, subj_discrete]
        ece_subjects = [subj_edc, subj_dsd, subj_signals]
        
        # Student attendance patterns: (absent_days_offsets)
        attendance_profiles = {
            '23CS001': (4, 11),         # ~86%
            '23CS002': (7,),            # ~93%
            '23CS003': (2, 5, 9),       # ~80%
            '23CS004': (1, 3, 6, 8, 12),# ~67% (Low Attendance Alert)
            '23CS005': (10,),           # ~93%
            '23CS006': (2, 4, 7, 11),   # ~73% (Low Attendance Alert)
            '23EC001': (5,),            # ~93%
            '23EC002': (3, 9),          # ~86%
            '23EC003': (1, 4, 6, 8, 11),# ~67% (Low Attendance Alert)
        }

        att_count = 0
        for days_ago in range(1, 16):
            check_date = today - timedelta(days=days_ago)
            if check_date.weekday() >= 6:  # Skip Sundays
                continue

            for roll, student_obj in created_students.items():
                target_subjects = cse_subjects if student_obj.department == cse_dept else (ece_subjects if student_obj.department == ece_dept else [])
                absent_days = attendance_profiles.get(roll, (4,))
                
                for subj in target_subjects:
                    status = 'ABSENT' if days_ago in absent_days else 'PRESENT'
                    faculty_assignee = fac_john if subj in (subj_dbms, subj_java, subj_dbms_lab) else (fac_sarah if student_obj.department == ece_dept else fac_hod)
                    
                    Attendance.objects.update_or_create(
                        student=student_obj,
                        subject=subj,
                        date=check_date,
                        defaults={'status': status, 'faculty': faculty_assignee}
                    )
                    att_count += 1

        self.stdout.write(self.style.SUCCESS(f"[OK] Historical Attendance records generated ({att_count} records)"))

        # 9. Exams, Submission Batches & Marks
        mid1_exam, _ = Exam.objects.get_or_create(
            name='Mid-Term Examination 1',
            academic_year='2024-2025',
            semester=3,
            defaults={
                'exam_type': 'MID_TERM_1',
                'start_date': date(2024, 10, 15),
                'end_date': date(2024, 10, 22),
                'max_internal_marks': 30,
                'max_external_marks': 70,
                'is_published': True,
                'declared_at': timezone.now(),
                'declaration_note': 'Official Mid-Term 1 Assessment Marks'
            }
        )

        sem_end_exam, _ = Exam.objects.get_or_create(
            name='Semester End Regular Examination',
            academic_year='2024-2025',
            semester=2,
            defaults={
                'exam_type': 'SEMESTER_END',
                'start_date': date(2024, 5, 10),
                'end_date': date(2024, 5, 25),
                'max_internal_marks': 30,
                'max_external_marks': 70,
                'is_published': True,
                'declared_at': timezone.now(),
                'declaration_note': 'Official Regular Semester End Examination Results declared by Controller of Examinations.'
            }
        )

        # Pre-seed Submission Batches for Mid 1
        batches_map = {}
        for subj in cse_subjects:
            faculty_assignee = fac_john if subj in (subj_dbms, subj_java, subj_dbms_lab) else fac_hod
            b, _ = MarksSubmissionBatch.objects.get_or_create(
                subject=subj,
                exam=mid1_exam,
                faculty=faculty_assignee,
                defaults={
                    'status': 'VERIFIED_AND_POSTED',
                    'submitted_at': timezone.now() - timedelta(days=15),
                    'verified_by': admin_user,
                    'verified_at': timezone.now() - timedelta(days=14),
                    'admin_remarks': 'Verified & Approved by College Admin'
                }
            )
            batches_map[(subj.id, mid1_exam.id)] = (b, faculty_assignee)

        for subj in ece_subjects:
            b, _ = MarksSubmissionBatch.objects.get_or_create(
                subject=subj,
                exam=mid1_exam,
                faculty=fac_sarah,
                defaults={
                    'status': 'VERIFIED_AND_POSTED',
                    'submitted_at': timezone.now() - timedelta(days=15),
                    'verified_by': admin_user,
                    'verified_at': timezone.now() - timedelta(days=14),
                    'admin_remarks': 'Verified & Approved by College Admin'
                }
            )
            batches_map[(subj.id, mid1_exam.id)] = (b, fac_sarah)

        # Marks data per student
        for roll, student_obj in created_students.items():
            target_subjects = cse_subjects if student_obj.department == cse_dept else (ece_subjects if student_obj.department == ece_dept else [])
            for subj in target_subjects:
                batch_info = batches_map.get((subj.id, mid1_exam.id))
                batch_obj = batch_info[0] if batch_info else None
                faculty_obj = batch_info[1] if batch_info else None

                # Mid-Term 1 Marks (Faculty Entry -> Admin Verified)
                internal_mid1 = min(30.0, max(15.0, round(student_obj.cgpa * 2.9 + 2.0, 1)))
                Marks.objects.update_or_create(
                    student=student_obj,
                    subject=subj,
                    exam=mid1_exam,
                    defaults={
                        'batch': batch_obj,
                        'internal_marks': internal_mid1,
                        'external_marks': 0.0,
                        'total_marks': internal_mid1,
                        'grade': Marks.calculate_grade(internal_mid1 * (100 / 30)),
                        'is_passed': internal_mid1 >= 12.0,
                        'verification_status': 'VERIFIED_AND_POSTED',
                        'is_posted': True,
                        'submitted_by_faculty': faculty_obj,
                        'verified_by_admin': admin_user,
                        'verified_at': timezone.now() - timedelta(days=14),
                        'admin_remarks': 'Verified & Approved by College Admin'
                    }
                )

                # Semester End Exam Marks (Exam Branch Centre Entry -> Admin Declared)
                internal_sem = min(30.0, max(18.0, round(student_obj.cgpa * 3.0 + 1.0, 1)))
                external_sem = min(70.0, max(30.0, round(student_obj.cgpa * 7.0 - 2.0, 1)))
                tot = internal_sem + external_sem
                Marks.objects.update_or_create(
                    student=student_obj,
                    subject=subj,
                    exam=sem_end_exam,
                    defaults={
                        'internal_marks': internal_sem,
                        'external_marks': external_sem,
                        'total_marks': tot,
                        'grade': Marks.calculate_grade(tot),
                        'is_passed': tot >= 40.0 and external_sem >= 25.0,
                        'verification_status': 'VERIFIED_AND_POSTED',
                        'is_posted': True,
                        'verified_by_admin': admin_user,
                        'verified_at': timezone.now() - timedelta(days=5),
                        'admin_remarks': 'Certified by Examination Branch Centre'
                    }
                )

        self.stdout.write(self.style.SUCCESS("[OK] Examination results, submission batches & verified marks seeded for all students"))

        # 10. Notices
        notices_data = [
            (
                "Mandatory 75% Minimum Attendance Rule for Semester End Examinations",
                "As per Academic Regulation Section 4.2, students must maintain a minimum of 75% attendance in aggregate across all subjects. Condonation of attendance between 65% and 75% is strictly granted only on verified medical grounds upon payment of a prescribed condonation fee of Rs. 1,000. Students with attendance below 65% will be detained and not permitted to write final examinations.",
                "ACADEMIC",
                "ALL",
                True
            ),
            (
                "Mid-Term Examination 1 Schedule Announced (October 2024)",
                "The First Mid-Term Examinations for B.Tech II Year (Semester 3) are scheduled to commence from October 15, 2024 to October 22, 2024. The examination duration is 90 minutes (30 Marks total). Timetable and seating plans will be displayed on the department notice boards.",
                "EXAM",
                "STUDENTS",
                True
            ),
            (
                "Annual National Technical Symposium & Hackathon 'TECHFEST-2025'",
                "The Department of Computer Science & Engineering is organizing the National Level 36-Hour Hackathon on Artificial Intelligence, Web3 & Cloud Systems on November 18-19, 2024. Cash prizes worth Rs. 1,50,000 to be won. Register through the student portal.",
                "EVENT",
                "ALL",
                False
            ),
            (
                "Campus Placement Drive: Top Tier-1 Tech Companies Visiting Campus",
                "Campus placement registrations for eligible 3rd and 4th year students are now active. Eligibility criterion: Minimum 65% aggregate or 7.0 CGPA with no active backlogs. Training sessions on Data Structures, System Design, and Soft Skills start this Saturday.",
                "PLACEMENT",
                "STUDENTS",
                False
            ),
            (
                "Fee Payment Deadline & Late Fine Notice for Academic Year 2024-25",
                "The last date for semester tuition and laboratory fee payment without fine is September 30, 2024. A late fee of Rs. 500 will apply from October 1 to October 10. Thereafter, Rs. 100 per day fine will be levied. Payments can be completed online via the student accounts section.",
                "ACADEMIC",
                "STUDENTS",
                False
            ),
        ]

        for title, content, cat, aud, pinned in notices_data:
            Notice.objects.get_or_create(
                title=title,
                defaults={
                    'content': content,
                    'category': cat,
                    'target_audience': aud,
                    'posted_by': admin_user,
                    'is_pinned': pinned,
                    'is_active': True
                }
            )
        self.stdout.write(self.style.SUCCESS("[OK] Official notices and circulars created"))

        # 11. College Knowledge Documents (Ground Truth for RAG AI Assistant)
        knowledge_docs_data = [
            (
                "Academic Regulations & Grading Policy (R24)",
                "REGULATIONS",
                cse_dept,
                """COLLEGE ACADEMIC REGULATIONS & POLICIES (REGULATION R24)

1. ATTENDANCE REQUIREMENTS:
- Minimum aggregate attendance of 75% is mandatory to be eligible to appear for the Semester End Examinations (SEE).
- Condonation of attendance shortage: Shortage between 65% and 74.9% may be condoned by the College Academic Committee on genuine medical grounds upon submission of valid medical certificate and payment of Rs. 1,000 condonation fee.
- Detention Rule: Students having attendance below 65% aggregate are NOT eligible for condonation and shall be detained, requiring them to repeat the semester.

2. EXAMINATION & EVALUATION SCHEME:
- Total Marks per Subject: 100 Marks (30 Internal Marks + 70 External / Semester End Exam Marks).
- Internal Assessment (30 Marks):
  * Best of Two Mid-Term Exams: 20 Marks
  * Assignments & Quizzes: 5 Marks
  * Class Attendance & Active Participation: 5 Marks
- External Exam (70 Marks): 3-Hour written examination.
- Minimum Passing Marks: 40% in Total (Internal + External combined) AND minimum 35% (25/70) in the External Semester Exam.

3. GRADING SYSTEM & SGPA / CGPA FORMULA:
- Outstanding (O): 90-100 Marks -> Grade Point 10.0
- Excellent (A+): 80-89 Marks -> Grade Point 9.0
- Very Good (A): 70-79 Marks -> Grade Point 8.0
- Good (B+): 60-69 Marks -> Grade Point 7.0
- Above Average (B): 50-59 Marks -> Grade Point 6.0
- Average (C): 40-49 Marks -> Grade Point 5.0
- Fail (F): Below 40 Marks -> Grade Point 0.0

SGPA Calculation Formula:
SGPA = Sum of (Subject Credits * Grade Points Earned) / Total Semester Credits.
CGPA = Sum of (Total Credits in all semesters * SGPA) / Total Cumulative Credits."""
            ),
            (
                "Computer Science & Engineering (CSE) 3rd Semester Syllabus & Curriculum",
                "SYLLABUS",
                cse_dept,
                """DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING - B.TECH SEMESTER 3 SYLLABUS

1. CS301 - Data Structures and Algorithms (4 Credits)
- Unit 1: Introduction to Data Structures, Asymptotic Notations (Big-O, Omega, Theta), Arrays, Dynamic Memory Allocation, Singly and Doubly Linked Lists.
- Unit 2: Stacks (Applications: Infix to Postfix, Recursion) and Queues (Circular Queue, Priority Queue, Deque).
- Unit 3: Trees: Binary Trees, Binary Search Tree (BST) operations, AVL Trees with balance rotations, Red-Black Trees, B-Trees.
- Unit 4: Graphs: Representations (Adjacency Matrix & List), Traversals (BFS, DFS), Minimum Spanning Trees (Prim's & Kruskal's), Shortest Paths (Dijkstra's & Bellman-Ford).
- Unit 5: Searching & Sorting Algorithms: Quicksort, Mergesort, Heapsort, Radix Sort, Hashing techniques and Collision Resolution.

2. CS302 - Database Management Systems (4 Credits)
- Unit 1: Database System Architecture, Data Models, Schemas, Instances, 3-Tier Architecture, ER Diagrams, Relational Constraints.
- Unit 2: Relational Algebra & Calculus, SQL (DDL, DML, DCL, TCL), Complex Nested Subqueries, Joins, Views and Indexing.
- Unit 3: Normalization Theory: Functional Dependencies, Decomposition properties, 1NF, 2NF, 3NF, BCNF, Multi-valued dependencies and 4NF.
- Unit 4: Transaction Processing: ACID Properties, Serializability, Concurrency Control, Two-Phase Locking (2PL), Deadlock Detection and Recovery.
- Unit 5: Storage and Query Optimization: B+ Tree Indexing, Hashing, Query Processing phases, Cost Estimation.

3. CS304 - Object-Oriented Programming with Java (3 Credits)
- Covers OOP principles, Inheritance, Polymorphism, Abstract classes, Interfaces, Packages, Exception Handling, Multi-threading, Collections API (ArrayList, HashMap, HashSet), File I/O and JDBC database integration."""
            ),
            (
                "Fee Structure, Scholarships & Payment Guidelines",
                "FEE_STRUCTURE",
                None,
                """COLLEGE FEE STRUCTURE & FINANCIAL AID GUIDELINES (ACADEMIC YEAR 2024-2025)

1. TUITION & ANNUAL FEES:
- B.Tech (CSE / IT / AI & ML / Data Science): Rs. 1,20,000 per academic year (payable in 2 semester installments of Rs. 60,000).
- B.Tech (ECE / EEE / Mechanical / Civil): Rs. 95,000 per academic year.
- Special Laboratory, Digital Library & Internet Fee: Rs. 10,000 per year.
- University Examination Fee: Rs. 1,800 per semester.

2. FEE PAYMENT TIMELINES & LATE PENALTIES:
- Semester Fee Due Date: Within 15 days of semester commencement.
- Grace Period: Up to 10 days with a flat late fine of Rs. 500.
- Subsequent Delay: Rs. 100 per day after grace period.
- Hall Ticket Clearance: No student with pending fee dues will be issued the Semester Examination Hall Ticket.

3. SCHOLARSHIPS & MERIT REWARD SCHEMES:
- Academic Merit Scholarship: 50% Tuition Fee waiver for students scoring CGPA > 9.5 in the previous academic year.
- 25% Fee waiver for CGPA between 9.0 and 9.49.
- State Government Fee Reimbursement (JVD / E-Pass) applicable for eligible category students.
- Need-based Student Support Fund available through the Office of Dean Student Affairs."""
            ),
            (
                "Campus Hostel Rules, Facilities & Code of Conduct",
                "FAQ",
                None,
                """CAMPUS HOSTEL REGULATIONS & GENERAL STUDENT LIFE FAQ

1. HOSTEL GATE TIMINGS & CURFEW:
- Main Campus & Hostel Gate Closes: 9:00 PM on weekdays (Monday to Saturday) and 9:30 PM on Sundays.
- Late entry requires prior written approval or parent authorization via registered SMS/Portal.
- Night out permission / Outstation leave must be applied at least 24 hours in advance on the student portal.

2. CAMPUS FACILITIES & TIMINGS:
- Central Library: Open 8:00 AM to 10:00 PM (Monday to Saturday); Sunday: 10:00 AM to 5:00 PM.
- Digital Library & AI Innovation Lab: Open 24/7 with biometric badge access.
- Gymnasium & Sports Complex: 6:00 AM - 8:30 AM (Morning) & 4:30 PM - 8:00 PM (Evening).
- Health Care Center: 24/7 Doctor & Ambulance service available on campus (Ph: Ext 108).
- Cafeteria & Food Court: 7:30 AM to 10:30 PM daily.

3. ANTI-RAGGING & ZERO TOLERANCE POLICY:
- Ragging in any form is strictly prohibited under the Supreme Court of India directives and UGC regulations.
- Anti-Ragging Toll-Free Helpline: 1800-180-5522.
- Violators face immediate suspension, FIR, and rustication from the institution."""
            ),
        ]

        doc_count = 0
        chunk_total = 0
        for title, doc_type, dept, text_content in knowledge_docs_data:
            doc, _ = CollegeDocument.objects.get_or_create(
                title=title,
                defaults={
                    'document_type': doc_type,
                    'department': dept,
                    'description': f"Official college document containing verified rules, schedules and policies for {title}.",
                    'uploaded_by': admin_user,
                }
            )
            # Save file content
            filename = f"{title.lower().replace(' ', '_')[:30]}.txt"
            doc.file.save(filename, ContentFile(text_content.encode('utf-8')), save=True)

            # Process and index immediately into RAG Vector Store
            try:
                num_chunks = process_and_index_document(doc)
                chunk_total += num_chunks
                doc_count += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Warning indexing doc {title}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"[OK] Seeded and Vector Indexed {doc_count} College Knowledge Documents ({chunk_total} chunks in vector_db/)"))

        # 12. Multi-Role Communication & Message Box Seeding
        # Message 1: Student (23CS001) -> Admin (Fee / Administrative Grievance)
        msg1, _ = Message.objects.get_or_create(
            sender=created_students['23CS001'].user,
            recipient=admin_user,
            recipient_role='ADMIN',
            category='ADMIN_SUPPORT',
            subject='Semester Fee Receipt Verification & Scholarship Status',
            defaults={
                'body': 'Respected Administration,\n\nI have successfully paid my Semester 3 tuition fee via net banking on September 12. However, my portal status still shows "Pending Verification". Kindly update my fee clearance so I can register for semester exams.\n\nThank you,\nSrikanth Verma (23CS001)',
                'department': cse_dept,
                'is_read': False
            }
        )

        # Message 2: Faculty (prof_john) -> Admin (Infrastructure Requisition)
        msg2, _ = Message.objects.get_or_create(
            sender=john_user,
            recipient=admin_user,
            recipient_role='ADMIN',
            category='ADMIN_SUPPORT',
            subject='Requisition for High-Performance GPU Hardware in AI Lab',
            defaults={
                'body': 'Dear College Administration,\n\nTo support the newly introduced B.Tech 3rd Semester Deep Learning and DBMS Lab curriculum, we urgently require 10 additional workstations equipped with NVIDIA RTX 4070 GPUs. Detailed specification document is prepared.\n\nRegards,\nProf. John Doe (Department of CSE)',
                'department': cse_dept,
                'is_read': False
            }
        )

        # Message 3: Faculty (prof_john) -> HOD (faculty_hod) (Departmental Schedule Adjust)
        msg3, _ = Message.objects.get_or_create(
            sender=john_user,
            recipient=hod_user,
            recipient_role='HOD',
            category='ACADEMIC',
            subject='DBMS Lab Batch Allocation & Friday Timetable Adjustment',
            defaults={
                'body': 'Respected HOD Sir,\n\nDue to the increased batch strength of CSE Section A (60 students), we propose splitting the Friday 2:15 PM DBMS Lab into two parallel batches (Batch A1 in LAB-304, Batch A2 in LAB-305). Please approve the schedule adjustment.\n\nBest regards,\nProf. John Doe',
                'department': cse_dept,
                'is_read': False
            }
        )

        # Message 4: HOD (faculty_hod) -> Student (23CS001) (Advisory / Project Submission)
        msg4, _ = Message.objects.get_or_create(
            sender=hod_user,
            recipient=created_students['23CS001'].user,
            recipient_role='STUDENT',
            category='HOD_CIRCULAR',
            subject='Minor Project Team Registration & Guide Allocation Notice',
            defaults={
                'body': 'Dear Srikanth,\n\nThis is an official departmental advisory for B.Tech Semester 3. Please finalize your 3-member project team and submit the project abstract along with your preferred faculty mentor before October 10.\n\nDr. Robert Vance\nHead of Department, CSE',
                'department': cse_dept,
                'is_read': False
            }
        )

        # Message 5: Student (23CS002) -> Faculty (prof_john) (Academic Doubts)
        msg5, _ = Message.objects.get_or_create(
            sender=created_students['23CS002'].user,
            recipient=john_user,
            recipient_role='FACULTY',
            category='ACADEMIC',
            subject='Query regarding Boyce-Codd Normal Form (BCNF) Lossless Decomposition',
            defaults={
                'body': 'Dear Prof. John,\n\nWhile solving the DBMS Assignment 2, I had a doubt regarding decomposing a relation into BCNF while preserving functional dependencies. Could you please clarify if all BCNF decompositions guarantee dependency preservation?\n\nSincerely,\nAnanya Sharma (23CS002)',
                'department': cse_dept,
                'is_read': False
            }
        )
        self.stdout.write(self.style.SUCCESS("[OK] Multi-Role Communication messages seeded (Student->Admin, Faculty->Admin, Faculty->HOD, HOD->Student, Student->Faculty)"))

        # 13. Fee Structures, Student Fee Demands & Payment Receipts
        fee_catalogs = [
            (cse_dept, 3, FeeCategory.TUITION, "B.Tech Semester 3 College Tuition Fee", Decimal('60000.00'), date(2024, 9, 30)),
            (cse_dept, 3, FeeCategory.EXAM, "Semester End Regular Examination Fee (SEE)", Decimal('1800.00'), date(2024, 10, 15)),
            (cse_dept, 3, FeeCategory.LAB, "Special AI / Systems Laboratory & Internet Fee", Decimal('5000.00'), date(2024, 10, 5)),
            (cse_dept, 3, FeeCategory.LIBRARY, "Digital Library & Technical Infrastructure Fee", Decimal('2500.00'), date(2024, 9, 30)),
            (cse_dept, 3, FeeCategory.HOSTEL_TRANSPORT, "Campus Transport & Amenities Fee", Decimal('4000.00'), date(2024, 10, 20)),
            
            (ece_dept, 3, FeeCategory.TUITION, "B.Tech Semester 3 College Tuition Fee", Decimal('47500.00'), date(2024, 9, 30)),
            (ece_dept, 3, FeeCategory.EXAM, "Semester End Regular Examination Fee (SEE)", Decimal('1800.00'), date(2024, 10, 15)),
            (ece_dept, 3, FeeCategory.LAB, "VLSI & Embedded Systems Laboratory Fee", Decimal('4500.00'), date(2024, 10, 5)),
            (ece_dept, 3, FeeCategory.LIBRARY, "Digital Library & Technical Infrastructure Fee", Decimal('2500.00'), date(2024, 9, 30)),
        ]

        for dept, sem, cat, title, amt, d_date in fee_catalogs:
            FeeStructure.objects.get_or_create(
                department=dept,
                semester=sem,
                category=cat,
                title=title,
                academic_year='2024-2025',
                defaults={
                    'amount': amt,
                    'due_date': d_date,
                    'description': f"Official fee structure demand for {dept.code} Semester {sem}"
                }
            )

        # Seed StudentFee demands and payment history
        for roll, student_obj in created_students.items():
            dept = student_obj.department
            sem = student_obj.semester
            
            # Base Tuition
            tuition_amt = Decimal('60000.00') if dept == cse_dept else Decimal('47500.00')
            tf, _ = StudentFee.objects.get_or_create(
                student=student_obj,
                category=FeeCategory.TUITION,
                title=f"B.Tech Semester {sem} College Tuition Fee",
                academic_year='2024-2025',
                semester=sem,
                defaults={
                    'amount': tuition_amt,
                    'due_date': date(2024, 9, 30)
                }
            )

            # Exam Fee
            ef, _ = StudentFee.objects.get_or_create(
                student=student_obj,
                category=FeeCategory.EXAM,
                title="Semester End Regular Examination Fee (SEE)",
                academic_year='2024-2025',
                semester=sem,
                defaults={
                    'amount': Decimal('1800.00'),
                    'due_date': date(2024, 10, 15)
                }
            )

            # Lab Fee
            lf, _ = StudentFee.objects.get_or_create(
                student=student_obj,
                category=FeeCategory.LAB,
                title="Laboratory, Internet & Computing Infrastructure Fee",
                academic_year='2024-2025',
                semester=sem,
                defaults={
                    'amount': Decimal('5000.00'),
                    'due_date': date(2024, 10, 5)
                }
            )

            # Library Fee
            lbf, _ = StudentFee.objects.get_or_create(
                student=student_obj,
                category=FeeCategory.LIBRARY,
                title="Digital Library & Journal Access Fee",
                academic_year='2024-2025',
                semester=sem,
                defaults={
                    'amount': Decimal('2500.00'),
                    'due_date': date(2024, 9, 30)
                }
            )

            # Seed realistic payments for test students:
            # 23CS001 (Srikanth): Fully Paid Tuition & Exam
            if roll == '23CS001':
                if not tf.payments.exists():
                    FeePayment.objects.create(
                        student_fee=tf,
                        student=student_obj,
                        amount_paid=Decimal('60000.00'),
                        payment_mode='ONLINE_UPI',
                        transaction_id='UPI-20240901-789012',
                        is_verified=True,
                        remarks="Annual tuition fee installment paid online"
                    )
                if not ef.payments.exists():
                    FeePayment.objects.create(
                        student_fee=ef,
                        student=student_obj,
                        amount_paid=Decimal('1800.00'),
                        payment_mode='ONLINE_UPI',
                        transaction_id='UPI-20240915-334102',
                        is_verified=True,
                        remarks="Semester regular exam fee cleared"
                    )
            # 23CS002 (Ananya): Paid Tuition & Lab
            elif roll == '23CS002':
                if not tf.payments.exists():
                    FeePayment.objects.create(
                        student_fee=tf,
                        student=student_obj,
                        amount_paid=Decimal('60000.00'),
                        payment_mode='NET_BANKING',
                        transaction_id='NET-20240905-992144',
                        is_verified=True,
                        remarks="Semester tuition fee paid via NetBanking"
                    )
            # 23CS004 (Rohan): Partial Tuition payment
            elif roll == '23CS004':
                if not tf.payments.exists():
                    FeePayment.objects.create(
                        student_fee=tf,
                        student=student_obj,
                        amount_paid=Decimal('30000.00'),
                        payment_mode='ONLINE_UPI',
                        transaction_id='UPI-20240908-112344',
                        is_verified=True,
                        remarks="First 50% tuition installment paid"
                    )

        self.stdout.write(self.style.SUCCESS("[OK] Fee structures, student fee demands & payment transactions seeded"))

        self.stdout.write(self.style.SUCCESS("[SUCCESS] ALL SAMPLE DATA, RESULTS & FEE LEDGERS SEEDED SUCCESSFULLY!"))
