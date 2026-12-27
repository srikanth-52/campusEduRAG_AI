from django.urls import path
from . import views

app_name = 'administration'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('departments/', views.departments_view, name='departments'),
    path('faculty/', views.faculty_list_view, name='faculty_list'),
    path('faculty/bulk-upload/', views.faculty_bulk_upload_view, name='faculty_bulk_upload'),
    path('faculty/sample-csv/', views.faculty_csv_template_view, name='faculty_csv_template'),
    path('faculty/<int:faculty_id>/edit/', views.edit_faculty_view, name='edit_faculty'),
    path('faculty/<int:faculty_id>/delete/', views.delete_faculty_view, name='delete_faculty'),
    path('students/', views.student_list_view, name='student_list'),
    path('students/bulk-upload/', views.student_bulk_upload_view, name='student_bulk_upload'),
    path('students/sample-csv/', views.student_csv_template_view, name='student_csv_template'),
    path('students/<int:student_id>/edit/', views.edit_student_view, name='edit_student'),
    path('students/<int:student_id>/delete/', views.delete_student_view, name='delete_student'),
    path('documents/', views.documents_management_view, name='documents'),
    path('notices/', views.notices_management_view, name='notices'),
    path('reindex-all/', views.reindex_all_view, name='reindex_all'),
    path('query-logs/', views.query_logs_view, name='query_logs'),
    path('results/', views.results_management_view, name='results_management'),
    path('results/batch/<int:batch_id>/', views.review_batch_view, name='review_batch'),
    path('results/batch/<int:batch_id>/quick-verify/', views.quick_verify_batch_view, name='quick_verify_batch'),
    path('results/exam-branch-entry/', views.exam_branch_entry_view, name='exam_branch_entry'),
    path('results/<int:exam_id>/toggle/', views.publish_exam_results_view, name='publish_exam_results'),
    path('results/<int:exam_id>/marks/', views.admin_exam_marks_view, name='admin_exam_marks'),
]

