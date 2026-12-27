from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import LoginForm, UserProfileForm
from .models import User

def landing_view(request):
    """Redirect root URL directly to dashboard (if logged in) or login page."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')
    return redirect('accounts:login')

def login_view(request):
    """Handles multi-role authentication (Admin, Faculty, Student with Roll Number)."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')

    role_param = request.GET.get('role', 'student').lower()

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data['user']
            login(request, user)
            messages.success(request, f"Welcome back, {user.display_name}!")
            
            # Check for 'next' parameter
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('accounts:dashboard_redirect')
    else:
        form = LoginForm()

    context = {
        'form': form,
        'role_param': role_param,
    }
    return render(request, 'accounts/login.html', context)

def logout_view(request):
    """Logs the user out and redirects to landing page."""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('accounts:login')

@login_required
def dashboard_redirect(request):
    """Smart router sending user to their respective role dashboard."""
    user = request.user
    if user.is_admin_role or user.is_superuser:
        return redirect('administration:dashboard')
    elif user.is_faculty_role:
        return redirect('faculty:dashboard')
    elif user.is_student_role:
        return redirect('students:dashboard')
    else:
        logout(request)
        messages.warning(request, "Account role not recognized. Please contact admin.")
        return redirect('accounts:login')

@login_required
def profile_view(request):
    """View user profile. Only admin is authorized to edit user details."""
    user = request.user
    student_profile = None
    faculty_profile = None

    if user.is_student_role:
        student_profile = getattr(user, 'student_profile', None)
    elif user.is_faculty_role:
        faculty_profile = getattr(user, 'faculty_profile', None)

    if request.method == 'POST':
        if not (user.is_admin_role or user.is_superuser):
            messages.error(request, "Permission Denied: Only College Administrators are authorized to edit student and faculty records.")
            return redirect('accounts:profile')

        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your administrator profile has been updated successfully.")
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=user)

    context = {
        'form': form,
        'student_profile': student_profile,
        'faculty_profile': faculty_profile,
        'is_admin': user.is_admin_role or user.is_superuser,
    }
    return render(request, 'accounts/profile.html', context)
