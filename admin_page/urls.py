from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('members/', views.members, name='members'),
    path('export-members/', views.export_members, name='export_members'),
    path('download-template/', views.download_template, name='download_template'),
    path('import-members/', views.import_members, name='import_members'),
    path('add-member/', views.add_member, name='add_member'),
    path('update-member/<int:member_id>/', views.update_member, name='update_member'),
    path('delete-member/<int:member_id>/', views.delete_member, name='delete_member'),
]