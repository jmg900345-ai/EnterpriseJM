from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'), # Assuming your home view is named 'home'
    path('signup/', views.signup_view, name='signup'),
    path('verify-email/', views.verify_email_view, name='verify_email'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/notifications/', views.get_notifications, name='get_notifications'),
    path('api/notifications/<int:notif_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/read-all/', views.mark_all_read, name='mark_all_read'),
    path('api/notifications/<int:notif_id>/delete/', views.delete_notification, name='delete_notification'),
    path('api/notifications/create/', views.create_notification, name='create_notification'),
    path('projects/create/', views.create_project, name='create_project'),
     path('projects/<int:project_id>/toggle/', views.toggle_project_status, name='toggle_project_status'),
    path('projects/<int:project_id>/delete/', views.delete_project, name='delete_project'),
    path('profile/', views.profile_view, name='profile'),
    path('messages/', views.messages_view, name='messages_page'),
path('settings/', views.settings_view, name='settings_page'),
path('analytics/', views.analytics_view, name='analytics_page'),
path('calendar/', views.calendar_view, name='calendar_page'),
path( 'projects/', views.projects_view, name='projects_page'),



]



