from django.urls import path

from . import views

app_name = 'catalog'

urlpatterns = [
    path('products/search/', views.product_search, name='product_search'),
    path('settings/', views.settings_index, name='settings'),
    path('settings/backup/', views.export_backup, name='backup'),
    path('settings/<slug:ref>/', views.settings_tab, name='settings_tab'),
    path('settings/<slug:ref>/add/', views.settings_add, name='settings_add'),
    path('settings/<slug:ref>/<int:pk>/edit/', views.settings_edit, name='settings_edit'),
    path('settings/<slug:ref>/<int:pk>/delete/', views.settings_delete, name='settings_delete'),
]
