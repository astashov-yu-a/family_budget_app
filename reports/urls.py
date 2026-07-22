from django.urls import path

from . import views

app_name = 'reports'

urlpatterns = [
    path('reports/', views.reports_index, name='index'),
    path('export/', views.export_form, name='export'),
    path('export/download/', views.export_download, name='export_download'),
]
