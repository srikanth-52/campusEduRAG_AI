from django import forms
from django.contrib.auth import authenticate
from .models import User

class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Username or Roll Number (e.g. 23CS001)',
            'autocomplete': 'username',
            'id': 'login-username'
        }),
        label="Username / Roll Number"
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
            'id': 'login-password'
        }),
        label="Password"
    )
    role_hint = forms.CharField(
        required=False,
        widget=forms.HiddenInput(attrs={'id': 'selected-role-input'})
    )

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')

        if username and password:
            # 1. Try direct authentication with username
            user = authenticate(username=username, password=password)
            
            # 2. If not found, try finding user via Student Roll Number
            if user is None:
                try:
                    from students.models import Student
                    student = Student.objects.select_related('user').filter(roll_number__iexact=username).first()
                    if student and student.user:
                        user = authenticate(username=student.user.username, password=password)
                except Exception:
                    pass

            # 3. If not found, try finding user by email
            if user is None:
                try:
                    user_by_email = User.objects.filter(email__iexact=username).first()
                    if user_by_email:
                        user = authenticate(username=user_by_email.username, password=password)
                except Exception:
                    pass

            if user is None:
                raise forms.ValidationError("Invalid username/roll number or password. Please try again.")
            elif not user.is_active:
                raise forms.ValidationError("This account has been deactivated. Please contact administration.")
            
            cleaned_data['user'] = user

        return cleaned_data

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'avatar']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }
