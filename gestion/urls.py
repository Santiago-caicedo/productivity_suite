# gestion/urls.py (nuevo archivo)
from django.urls import path
from .views import add_to_inbox_view, calendar_events_api, calendar_view, client_create_view, client_delete_view, client_detail_view, client_edit_view, client_list_view, company_create_view, company_delete_view, company_detail_view, company_edit_view, company_list_view, dashboard_view, inbox_view, mark_notifications_as_read_view, note_create_view, note_delete_view, note_detail_view, note_edit_view, process_inbox_item_view, project_create_view, project_detail_view, my_tasks_view, register_view, search_view, semester_detail_view, subject_detail_view, today_view, toggle_task_focus_view, toggle_task_status_view, edit_task_view, delete_task_view, update_planned_date_view, weekly_planner_view, workspace_detail_view

urlpatterns = [
    path('', dashboard_view, name='dashboard'),
    path('proyecto/<int:pk>/', project_detail_view, name='project-detail'),
    path('proyectos/nuevo/', project_create_view, name='project-create'),
    path('mis-tareas/', my_tasks_view, name='my-tasks'),
    path('task/<int:pk>/toggle/', toggle_task_status_view, name='task-toggle-status'),
    path('task/<int:pk>/edit/', edit_task_view, name='task-edit'),
    path('task/<int:pk>/delete/', delete_task_view, name='task-delete'),

    path('companias/', company_list_view, name='company-list'),
    path('companias/<int:pk>/', company_detail_view, name='company-detail'),
    path('companias/nueva/', company_create_view, name='company-create'),
    path('companias/<int:pk>/editar/', company_edit_view, name='company-edit'),
    path('companias/<int:pk>/eliminar/', company_delete_view, name='company-delete'),


    path('clientes/', client_list_view, name='client-list'),
    path('clientes/<int:pk>/', client_detail_view, name='client-detail'),
    path('clientes/nuevo/', client_create_view, name='client-create'),
    path('clientes/<int:pk>/editar/', client_edit_view, name='client-edit'),
    path('clientes/<int:pk>/eliminar/', client_delete_view, name='client-delete'),

    path('calendario/', calendar_view, name='calendar'),
    path('api/eventos/', calendar_events_api, name='calendar-events'),

    path('cuentas/registro/', register_view, name='register'),

    path('api/notificaciones/marcar-como-leido/', mark_notifications_as_read_view, name='mark-notifications-as-read'),

    path('buscar/', search_view, name='search'),

    path('hoy/', today_view, name='today'),
    path('task/<int:pk>/toggle-focus/', toggle_task_focus_view, name='task-toggle-focus'),

    path('planificador-semanal/', weekly_planner_view, name='weekly-planner'),

    path('api/task/update-planned-date/', update_planned_date_view, name='update-planned-date'),

    # 👇 Nuevas URLs para el Inbox 👇
    path('bandeja-de-entrada/', inbox_view, name='inbox'),
    path('api/inbox/add/', add_to_inbox_view, name='add-to-inbox'),

    path('api/inbox/process/<int:pk>/', process_inbox_item_view, name='process-inbox-item'),

    path('espacio/<int:pk>/', workspace_detail_view, name='workspace-detail'),

    path('semestres/<int:pk>/', semester_detail_view, name='semester-detail'),

    path('materias/<int:pk>/', subject_detail_view, name='subject-detail'),

    # 👇 Nuevas URLs para la gestión de Apuntes 👇
    path('materia/<int:subject_pk>/nuevo-apunte/', note_create_view, name='note-create'),
    path('apuntes/<int:pk>/', note_detail_view, name='note-detail'),
    path('apuntes/<int:pk>/editar/', note_edit_view, name='note-edit'),
    path('apuntes/<int:pk>/eliminar/', note_delete_view, name='note-delete'),

]