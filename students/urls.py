from django.urls import path
from . import views

app_name = 'students'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('attendance/', views.attendance_view, name='attendance'),
    path('marks/', views.marks_view, name='marks'),
    path('results/', views.results_view, name='results'),
    path('timetable/', views.timetable_view, name='timetable'),
    path('materials/', views.materials_view, name='materials'),
]
