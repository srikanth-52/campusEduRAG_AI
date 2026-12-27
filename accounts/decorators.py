from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Please log in to access this page.")
                return redirect('accounts:login')
            
            # Superuser always has access
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
                
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            
            messages.error(request, "You are not authorized to view that page.")
            return redirect('accounts:dashboard_redirect')
        return _wrapped_view
    return decorator

def admin_required(view_func):
    return role_required(['ADMIN'])(view_func)

def faculty_required(view_func):
    return role_required(['FACULTY', 'HOD', 'ADMIN'])(view_func)

def hod_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this page.")
            return redirect('accounts:login')
        if request.user.is_superuser or request.user.role in ['ADMIN', 'HOD']:
            return view_func(request, *args, **kwargs)
        if hasattr(request.user, 'faculty_profile') and request.user.faculty_profile.designation == 'HOD':
            return view_func(request, *args, **kwargs)
        messages.error(request, "You are not authorized to view that page.")
        return redirect('accounts:dashboard_redirect')
    return _wrapped

def student_required(view_func):
    return role_required(['STUDENT'])(view_func)
