from django import forms
from .models import Faculty
from academics.models import Subject
from students.models import Student
from accounts.models import User
from documents.models import CollegeDocument

class MaterialUploadForm(forms.ModelForm):
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )

    class Meta:
        model = CollegeDocument
        fields = ['title', 'document_type', 'subject', 'department', 'file', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Unit 1 Lecture Notes - DBMS'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Brief description of the material...'}),
        }

    def __init__(self, *args, **kwargs):
        faculty = kwargs.pop('faculty', None)
        super().__init__(*args, **kwargs)
        if faculty:
            self.fields['subject'].queryset = faculty.assigned_subjects.all()
            self.fields['department'].initial = faculty.department

class DepartmentStudentEnrollmentForm(forms.ModelForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 23cs007'}))
    first_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'student@campus.edu'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))

    class Meta:
        model = Student
        fields = ['roll_number', 'year', 'semester', 'section', 'batch_year', 'cgpa']
        widgets = {
            'roll_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 23CS007'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'semester': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 10}),
            'section': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'A'}),
            'batch_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2023-2027'}),
            'cgpa': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': 0, 'max': 10}),
        }

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(f"Username '{username}' is already taken.")
        return username

    def clean_roll_number(self):
        roll_number = self.cleaned_data.get('roll_number', '').strip().upper()
        if Student.objects.filter(roll_number__iexact=roll_number).exists():
            raise forms.ValidationError(f"Student with Roll Number '{roll_number}' already exists.")
        return roll_number

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(f"A user with email '{email}' already exists.")
        return email
