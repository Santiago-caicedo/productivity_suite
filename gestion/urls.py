# gestion/urls.py (nuevo archivo)
from django.urls import path
from .views import dashboard_view, project_create_view, project_detail_view, my_tasks_view, toggle_task_status_view, edit_task_view, delete_task_view

urlpatterns = [
    path('', dashboard_view, name='dashboard'),
    path('proyecto/<int:pk>/', project_detail_view, name='project-detail'),
    path('proyectos/nuevo/', project_create_view, name='project-create'),
    path('mis-tareas/', my_tasks_view, name='my-tasks'),
    path('task/<int:pk>/toggle/', toggle_task_status_view, name='task-toggle-status'),
    path('task/<int:pk>/edit/', edit_task_view, name='task-edit'),
    path('task/<int:pk>/delete/', delete_task_view, name='task-delete'),
]