"""
URL configuration for student_portal project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Core Landing & Accounts
    path('', include('accounts.urls')),
    
    # Portal Modules
    path('administration/', include('administration.urls')),
    path('faculty/', include('faculty.urls')),
    path('students/', include('students.urls')),
    path('academics/', include('academics.urls')),
    path('attendance/', include('attendance.urls')),
    path('examinations/', include('examinations.urls')),
    path('notices/', include('notices.urls')),
    path('documents/', include('documents.urls')),
    path('chatbot/', include('chatbot.urls')),
    path('communication/', include('communication.urls', namespace='communication')),
    path('fees/', include('fees.urls', namespace='fees')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
