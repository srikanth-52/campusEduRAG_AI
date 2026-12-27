from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('', views.chat_view, name='chat'),
    path('api/ask/', views.api_ask_view, name='api_ask'),
    path('api/clear/', views.api_clear_history_view, name='api_clear'),
]
