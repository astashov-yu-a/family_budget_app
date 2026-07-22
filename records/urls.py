from django.urls import path

from . import views

app_name = 'records'

urlpatterns = [
    path('', views.record_list, name='list'),
    path('records/add/', views.record_add, name='add'),
    path('records/add/fields/', views.record_add_fields, name='add_fields'),
    path('records/add/item-row/', views.record_add_item_row, name='add_item_row'),
    path('records/save/', views.record_save, name='save'),
    path('records/<str:entry_type>/<int:pk>/edit/', views.record_edit, name='edit'),
    path('records/<str:entry_type>/<int:pk>/delete/', views.record_delete, name='delete'),
    path('records/<str:entry_type>/<int:pk>/detail/', views.record_detail, name='detail'),
    path('records/<str:entry_type>/<int:pk>/collapse/', views.record_collapse, name='collapse'),
]
