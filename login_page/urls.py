from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('', views.signin, name='signin'),
    path('process/', views.process_signin_out, name='process_signin_out'),
    path('calendar-data/', views.get_calendar_data, name='get_calendar_data'),
    path('date-details/', views.get_date_details, name='get_date_details'),
]