from django.urls import path
from . import views

app_name = 'communication'

urlpatterns = [
    path('', views.inbox_view, name='inbox'),
    path('sent/', views.sent_view, name='sent'),
    path('compose/', views.compose_view, name='compose'),
    path('message/<int:message_id>/', views.message_detail_view, name='detail'),
    path('message/<int:message_id>/delete/', views.delete_message_view, name='delete'),
]
