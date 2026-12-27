from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.document_list_view, name='list'),
    path('reindex/<int:doc_id>/', views.reindex_document_view, name='reindex'),
]
