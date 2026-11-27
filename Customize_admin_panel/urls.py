"""
URL configuration for Customize_admin_panel project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from employee import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('custom_login/',views.custom_login,name="custom_login"),
    path('custom_logout/',views.custom_logout,name="custom_logout"),
    path('add_subuser/', views.add_subuser, name='add_subuser'),
    path('subuser_list/', views.subuser_list, name='subuser_list'),
    path('forgot_password/',views.forgot_password,name="forgot_password"),
    path('reset-password/<uidb64>/<token>/',views.reset_password,name="reset_password"),
    path('',views.dashboard,name="dashboard"),
    path('add_employee/',views.add_employee,name="add_employee"),
    path('update_employee/',views.update_employee,name="update_employee"),
    path('delete_employee/',views.delete_employee,name="delete_employee"),
    path('display_employee/',views.display_employee,name="display_employee"),
    path('add_department/',views.add_department,name="add_department"),
    path('update_department/',views.update_department,name="update_department"),
    path('delete_department/',views.delete_department,name="delete_department"),
    path('display_department/',views.display_department,name="display_department"),
    path('add_attendance/',views.add_attendance,name="add_attendance"),
    path('update_attendance/',views.update_attendance,name="update_attendance"),
    path('delete_attendance/',views.delete_attendance,name="delete_attendance"),
    path('display_attendance/',views.display_attendance,name="display_attendance"),
    path('add_task/',views.add_task,name="add_task"),
    path('update_task/',views.update_task,name="update_task"),
    path('delete_task/',views.delete_task,name="delete_task"),
    path('display_task/',views.display_task,name="display_task"),
    path('add_project/',views.add_project,name="add_project"),
    path('update_project/',views.update_project,name="update_project"),
    path('delete_project/',views.delete_project,name="delete_project"),
    path('display_project/',views.display_project,name="display_project"),
]
