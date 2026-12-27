from django.urls import path
from . import views

app_name = 'academics'

urlpatterns = [
    path('subjects/', views.subject_list_view, name='subjects'),
]
