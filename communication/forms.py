from django import forms
from accounts.models import User
from academics.models import Department, Subject
from faculty.models import Faculty
from students.models import Student
from .models import Message

class ComposeMessageForm(forms.ModelForm):
    recipient_user = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Send To"
    )

    class Meta:
        model = Message
        fields = ['category', 'subject', 'body', 'attachment']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter message subject / topic'}),
            'body': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Type your message details here...'}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, sender=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.sender = sender
        
        recipient_choices = [('', '-- Select Recipient / Department Authority --')]
        
        # 1. College Administration (Always available to all roles)
        admin_users = User.objects.filter(role='ADMIN') | User.objects.filter(is_superuser=True)
        admin_users = admin_users.distinct()
        admin_group = []
        for adm in admin_users:
            admin_group.append((str(adm.id), f"College Admin ({adm.display_name})"))
        if admin_group:
            recipient_choices.append(('College Administration', admin_group))

        if sender:
            # 2. If Student is sending:
            if sender.is_student_role:
                student_profile = getattr(sender, 'student_profile', None)
                if student_profile:
                    dept = student_profile.department
                    # HOD
                    hod_faculty = Faculty.objects.filter(department=dept, designation='HOD').first() or getattr(dept, 'hod', None)
                    if hod_faculty:
                        recipient_choices.append(('Head of Department', [
                            (str(hod_faculty.user.id), f"HOD {dept.code} - {hod_faculty.display_name}")
                        ]))

                    # Assigned Faculty for student's department/semester
                    faculty_group = []
                    dept_faculty = Faculty.objects.filter(department=dept).exclude(designation='HOD').select_related('user')
                    for f in dept_faculty:
                        faculty_group.append((str(f.user.id), f"Prof. {f.display_name} ({f.get_designation_display()})"))
                    if faculty_group:
                        recipient_choices.append((f'{dept.code} Faculty Members', faculty_group))

            # 3. If Faculty is sending:
            elif sender.is_faculty_role:
                fac_profile = getattr(sender, 'faculty_profile', None)
                if fac_profile:
                    dept = fac_profile.department
                    # HOD (if sender is not HOD)
                    if not fac_profile.is_hod:
                        hod_faculty = Faculty.objects.filter(department=dept, designation='HOD').first() or getattr(dept, 'hod', None)
                        if hod_faculty and hod_faculty.user != sender:
                            recipient_choices.append(('Head of Department', [
                                (str(hod_faculty.user.id), f"HOD {dept.code} - {hod_faculty.display_name}")
                            ]))

                    # Department Faculty peers
                    peer_group = []
                    peers = Faculty.objects.filter(department=dept).exclude(user=sender).select_related('user')
                    for f in peers:
                        peer_group.append((str(f.user.id), f"{f.display_name} ({f.get_designation_display()})"))
                    if peer_group:
                        recipient_choices.append((f'{dept.code} Faculty Colleagues', peer_group))

                    # Students in Department
                    students_group = []
                    dept_students = Student.objects.filter(department=dept).select_related('user').order_by('semester', 'roll_number')[:40]
                    for s in dept_students:
                        students_group.append((str(s.user.id), f"{s.roll_number} - {s.display_name} (Sem {s.semester})"))
                    if students_group:
                        recipient_choices.append((f'{dept.code} Students', students_group))

            # 4. If Admin is sending:
            elif sender.is_admin_role or sender.is_superuser:
                # All Faculty
                fac_group = []
                for f in Faculty.objects.select_related('user', 'department').all():
                    fac_group.append((str(f.user.id), f"{f.display_name} ({f.department.code} - {f.get_designation_display()})"))
                if fac_group:
                    recipient_choices.append(('All Faculty Members', fac_group))

                # Students
                stud_group = []
                for s in Student.objects.select_related('user', 'department').all()[:50]:
                    stud_group.append((str(s.user.id), f"{s.roll_number} - {s.display_name} ({s.department.code})"))
                if stud_group:
                    recipient_choices.append(('All Enrolled Students', stud_group))

        self.fields['recipient_user'].choices = recipient_choices

class QuickReplyForm(forms.Form):
    body = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Type your quick reply here...'
        }),
        label="Reply Message"
    )
    attachment = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control form-control-sm'})
    )
