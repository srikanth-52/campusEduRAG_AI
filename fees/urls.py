from django.urls import path
from . import views

app_name = 'fees'

urlpatterns = [
    # Student Fee Portal
    path('', views.student_fees_view, name='student_fees'),
    path('pay/<int:fee_id>/', views.fee_pay_view, name='pay'),
    path('receipt/<int:payment_id>/', views.fee_receipt_view, name='receipt'),
    path('inquiry/submit/', views.fee_inquiry_submit_view, name='inquiry_submit'),

    # Admin Fee Portal
    path('admin/manage/', views.admin_fees_dashboard_view, name='admin_fees'),
    path('admin/demand/create/', views.admin_fee_demand_create_view, name='admin_demand_create'),
    path('admin/collect/<int:fee_id>/', views.admin_fee_manual_collect_view, name='admin_collect'),
]
