from django.urls import path
from . import views

app_name = 'faculty'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('students/', views.students_view, name='students'),
    path('attendance/', views.attendance_view, name='attendance'),
    path('marks/', views.marks_view, name='marks'),
    path('marks/template/<int:subject_id>/<int:exam_id>/', views.download_marks_template_view, name='download_marks_template'),
    path('marks/upload/', views.upload_mid_marks_csv_view, name='upload_mid_marks_csv'),
    path('hod/marks-review/', views.hod_marks_review_list_view, name='hod_marks_review_list'),
    path('hod/marks-review/<int:batch_id>/', views.hod_marks_review_detail_view, name='hod_marks_review_detail'),
    path('materials/', views.materials_view, name='materials'),
]
