# gestion/views.py
import json
from django.shortcuts import render, get_object_or_404, redirect
from .forms import ClientForm, CompanyForm, NoteForm, ProjectForm, TaskCreateForm, TaskEditForm
from .models import Client, Company, InboxItem, Note, Notification, Project, Semester, Subject, Task, Profile, Workspace   
from django.db.models import Count
from django.db.models import Q
from django.utils import timezone
from itertools import groupby
from operator import attrgetter
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views import generic
from django.urls import reverse
from datetime import date, datetime, timedelta

@login_required
def dashboard_view(request):
    # --- Lógica para actualizar la meta semanal (si se envía el formulario) ---
    if request.method == 'POST' and 'new_goal' in request.POST:
        new_goal = request.POST.get('new_goal')
        if new_goal.isdigit():
            # Usamos get_or_create para máxima seguridad, aunque el signal ya debería haberlo creado.
            profile, created = Profile.objects.get_or_create(user=request.user)
            profile.weekly_task_goal = int(new_goal)
            profile.save()
            return redirect('dashboard')

    # --- Lógica para las tarjetas de estadísticas ---
    active_projects = Project.objects.exclude(status='completed')
    pending_tasks_count = Task.objects.filter(
        assignee=request.user,
        status__in=['pending', 'in_progress']
    ).count()

    today_date = date.today()
    next_week = today_date + timedelta(days=7)
    tasks_due_soon_count = Task.objects.filter(
        assignee=request.user,
        status__in=['pending', 'in_progress'],
        due_date__date__range=[today_date, next_week]
    ).count()

    # --- Lógica para la gamificación (Metas Semanales) ---
    start_of_week = today_date - timedelta(days=today_date.weekday()) # Lunes de esta semana
    
    tasks_completed_this_week = Task.objects.filter(
        assignee=request.user,
        status='completed',
        completed_at__date__gte=start_of_week
    ).count()
    
    # Nos aseguramos de que el perfil exista antes de intentar acceder a él.
    profile, created = Profile.objects.get_or_create(user=request.user)
    weekly_goal = profile.weekly_task_goal
    progress_percentage = (tasks_completed_this_week / weekly_goal * 100) if weekly_goal > 0 else 0


    # --- Datos para el gráfico de Proyectos por Estado ---
    projects_by_status = Project.objects.values('status').annotate(count=Count('id'))
    status_labels = [item['status'] for item in projects_by_status]
    status_data = [item['count'] for item in projects_by_status]

    # --- Contexto final para el template ---
    context = {
        'projects': active_projects,
        'active_projects_count': active_projects.count(),
        'pending_tasks_count': pending_tasks_count,
        'tasks_due_soon_count': tasks_due_soon_count,
        'status_labels': status_labels,
        'status_data': status_data,
        'weekly_goal': weekly_goal,
        'tasks_completed_this_week': tasks_completed_this_week,
        'progress_percentage': int(progress_percentage),
    }
    return render(request, 'gestion/dashboard.html', context)
# VISTA 2: La nueva vista para crear proyectos
def project_create_view(request):
    # Si el método es POST, significa que el usuario ha enviado el formulario
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            form.save() # Guarda el nuevo proyecto en la base de datos
            return redirect('dashboard') # Redirige al dashboard principal
    # Si es GET, simplemente muestra el formulario vacío
    else:
        form = ProjectForm()

    context = {
        'form': form,
    }
    return render(request, 'gestion/project_create.html', context)


@login_required
def project_detail_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if request.method == 'POST':
        form = TaskCreateForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.assignee = request.user 
            task.save()

            Notification.objects.create(
                user=task.assignee,
                message=f"Nueva tarea asignada: '{task.title}' en el proyecto '{project.name}'.",
                link=reverse('project-detail', args=[project.pk])
            )
            
            return redirect('project-detail', pk=project.pk)
    else:
        form = TaskCreateForm()

    tasks = project.tasks.all()
    
    # --- 👇 INICIO DE LA CORRECCIÓN LÓGICA 👇 ---
    completed_tasks_count = tasks.filter(status='completed').count()
    pending_tasks_count = tasks.exclude(status='completed').count()
    # --- 👆 FIN DE LA CORRECCIÓN LÓGICA 👆 ---

    context = {
        'project': project,
        'tasks': tasks,
        'form': form,
        'completed_tasks_count': completed_tasks_count, # Nuevo dato para la plantilla
        'pending_tasks_count': pending_tasks_count,   # Nuevo dato para la plantilla
    }
    
    return render(request, 'gestion/project_detail.html', context)


# VISTA 4: La nueva vista para "Mis Tareas"
@login_required
def my_tasks_view(request):
    # --- Lógica de Filtros Mejorada ---
    client_filter = request.GET.get('client')
    project_filter = request.GET.get('project')

    # La base siempre son todas las tareas asignadas al usuario
    all_my_tasks = Task.objects.filter(assignee=request.user)

    # Revisamos si se envió un filtro de cliente y SI NO ESTÁ VACÍO
    if client_filter and client_filter != '':
        all_my_tasks = all_my_tasks.filter(project__client__id=client_filter)
    
    # Revisamos si se envió un filtro de proyecto y SI NO ESTÁ VACÍO
    if project_filter and project_filter != '':
        all_my_tasks = all_my_tasks.filter(project__id=project_filter)

    # --- Separación en columnas (sin cambios) ---
    pending_tasks = all_my_tasks.filter(status='pending').order_by('due_date')
    in_progress_tasks = all_my_tasks.filter(status='in_progress').order_by('due_date')
    completed_tasks = all_my_tasks.filter(status='completed').order_by('-due_date')[:10]

    # --- Datos para los menús de filtros (sin cambios) ---
    clients = Client.objects.all()
    projects = Project.objects.all()

    context = {
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'clients': clients,
        'projects': projects,
        'selected_client': client_filter, # Pasamos el valor para que el <select> lo recuerde
        'selected_project': project_filter,
    }
    return render(request, 'gestion/my_tasks.html', context)


@login_required
def toggle_task_status_view(request, pk):
    task = get_object_or_404(Task, pk=pk, assignee=request.user)

    if task.status == 'completed':
        task.status = 'pending'
        task.completed_at = None # Limpiamos la fecha si se reabre la tarea
    else:
        task.status = 'completed'
        task.completed_at = timezone.now() # Guardamos el momento exacto de la finalización
    
    task.save()
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


# VISTA 6: La nueva vista para editar una tarea
@login_required
def edit_task_view(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        # Usamos el formulario de EDICIÓN
        form = TaskEditForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect('project-detail', pk=task.project.pk)
    else:
        # Mostramos el formulario de EDICIÓN con los datos de la tarea
        form = TaskEditForm(instance=task)

    context = {
        'form': form,
        'task': task
    }
    return render(request, 'gestion/task_edit.html', context)


# VISTA 7: La nueva vista para eliminar una tarea
@login_required
def delete_task_view(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project_pk = task.project.pk # Guardamos el ID del proyecto antes de borrar la tarea
    
    # Solo eliminamos si la petición es POST para más seguridad
    if request.method == 'POST':
        task.delete()
    
    # Redirigimos de vuelta al proyecto
    return redirect('project-detail', pk=project_pk)


# --- VISTAS DE GESTIÓN DE COMPAÑÍAS ---

@login_required
def company_list_view(request):
    companies = Company.objects.all()
    context = {'companies': companies}
    return render(request, 'gestion/company_list.html', context)

@login_required
def company_create_view(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('company-list')
    else:
        form = CompanyForm()
    context = {'form': form}
    return render(request, 'gestion/company_form.html', context)

@login_required
def company_edit_view(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            return redirect('company-list')
    else:
        form = CompanyForm(instance=company)
    context = {'form': form, 'company': company}
    return render(request, 'gestion/company_form.html', context)

@login_required
def company_delete_view(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        company.delete()
        return redirect('company-list')
    context = {'company': company}
    return render(request, 'gestion/company_confirm_delete.html', context)


# --- VISTAS DE GESTIÓN DE CLIENTES ---

@login_required
def client_list_view(request):
    clients = Client.objects.all().select_related('company') # Optimización para cargar la compañía
    context = {'clients': clients}
    return render(request, 'gestion/client_list.html', context)

# gestion/views.py

@login_required
def client_create_view(request):
    # Obtenemos el ID de la compañía de la URL, si existe
    company_id = request.GET.get('company_id')
    initial_data = {}
    if company_id:
        initial_data['company'] = company_id

    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('client-list')
    else:
        # Pasamos los datos iniciales al formulario
        form = ClientForm(initial=initial_data)
        
    context = {'form': form}
    return render(request, 'gestion/client_form.html', context)

@login_required
def client_edit_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            return redirect('client-list')
    else:
        form = ClientForm(instance=client)
    context = {'form': form, 'client': client}
    return render(request, 'gestion/client_form.html', context)

@login_required
def client_delete_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        client.delete()
        return redirect('client-list')
    context = {'client': client}
    return render(request, 'gestion/client_confirm_delete.html', context)



# --- VISTAS DEL CALENDARIO ---

@login_required
def calendar_view(request):
    """
    Esta vista solo se encarga de renderizar la página HTML
    donde vivirá nuestro calendario.
    """
    return render(request, 'gestion/calendar.html')

@login_required
def calendar_events_api(request):
    """
    Esta vista actúa como una API. Proporciona los datos de los eventos
    en formato JSON que FullCalendar puede interpretar.
    """
    # Obtenemos todos los proyectos con fecha de entrega
    projects = Project.objects.filter(due_date__isnull=False)
    # Obtenemos todas las tareas con fecha de entrega
    tasks = Task.objects.filter(due_date__isnull=False)

    events = []

    # Agregamos los proyectos a la lista de eventos
    for project in projects:
        events.append({
            'title': f"Proyecto: {project.name}",
            'start': project.due_date.isoformat(),
            'url': reverse('project-detail', args=[project.pk]),
            'allDay': True, # Los proyectos se marcan como eventos de todo el día
            'backgroundColor': '#0d6efd', # Azul
            'borderColor': '#0d6efd'
        })

    # Agregamos las tareas a la lista de eventos
    for task in tasks:
        events.append({
            'title': task.title,
            'start': task.due_date.isoformat(),
            'url': reverse('project-detail', args=[task.project.pk]),
            'backgroundColor': '#198754' if task.status == 'completed' else '#dc3545', # Verde si está completa, rojo si no
            'borderColor': '#198754' if task.status == 'completed' else '#dc3545'
        })

    return JsonResponse(events, safe=False)



def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login') # Redirige al login después de un registro exitoso
    else:
        form = UserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})



# VISTA DE API PARA MARCAR NOTIFICACIONES COMO LEÍDAS
@login_required
def mark_notifications_as_read_view(request):
    if request.method == 'POST':
        # Buscamos todas las notificaciones no leídas del usuario y las actualizamos
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return JsonResponse({'status': 'ok'})
    # Si no es POST, devolvemos un error
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)


# VISTA PARA LA BÚSQUEDA GLOBAL
@login_required
def search_view(request):
    # Obtenemos el término de búsqueda de la URL (?q=...)
    query = request.GET.get('q')
    
    # Preparamos los contextos para los resultados
    projects = Project.objects.none() # QuerySet vacío por defecto
    tasks = Task.objects.none()
    clients = Client.objects.none()

    if query:
        # Buscamos en Proyectos por nombre o descripción
        projects = Project.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
        # Buscamos en Tareas por título o descripción (y que pertenezcan al usuario)
        tasks = Task.objects.filter(
            (Q(title__icontains=query) | Q(description__icontains=query)) & Q(assignee=request.user)
        )
        # Buscamos en Clientes por nombre
        clients = Client.objects.filter(name__icontains=query)

    context = {
        'query': query,
        'projects': projects,
        'tasks': tasks,
        'clients': clients,
    }
    return render(request, 'gestion/search_results.html', context)



@login_required
def client_detail_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    projects = client.projects.all()
    
    # --- Lógica para la tarjeta de estadísticas ---
    completed_projects_count = projects.filter(status='completed').count()
    active_projects_count = projects.exclude(status='completed').count()
    
    context = {
        'client': client,
        'projects': projects,
        'total_projects_count': projects.count(),
        'completed_projects_count': completed_projects_count,
        'active_projects_count': active_projects_count,
    }
    return render(request, 'gestion/client_detail.html', context)



# VISTA DE DETALLE DE COMPAÑÍA (ACTUALIZADA)
@login_required
def company_detail_view(request, pk):
    company = get_object_or_404(Company, pk=pk)
    clients = company.clients.all()
    
    # --- Lógica para la tarjeta de estadísticas ---
    total_clients_count = clients.count()
    # Contamos todos los proyectos donde el cliente pertenece a esta compañía
    total_projects_count = Project.objects.filter(client__company=company).count()
    
    context = {
        'company': company,
        'clients': clients,
        'total_clients_count': total_clients_count,
        'total_projects_count': total_projects_count,
    }
    return render(request, 'gestion/company_detail.html', context)



# VISTA PARA LA PÁGINA "HOY"
@login_required
def today_view(request):
    today = date.today()
    
    # Obtenemos todas las tareas relevantes para hoy
    all_tasks_for_today = Task.objects.filter(
        Q(assignee=request.user),
        Q(status__in=['pending', 'in_progress']),
        Q(due_date__date=today) | Q(is_focus=True) | Q(planned_date=today)
    ).distinct().order_by('due_date')

    # --- INICIO DE LA NUEVA LÓGICA ---
    # 1. Dividimos las tareas en dos grupos
    focus_tasks = all_tasks_for_today.filter(is_focus=True)
    other_tasks = all_tasks_for_today.filter(is_focus=False)

    # 2. Calculamos las estadísticas para el panel de progreso
    total_tasks_count = all_tasks_for_today.count()
    completed_today_count = Task.objects.filter(
        assignee=request.user,
        status='completed',
        completed_at__date=today
    ).count()
    
    progress_percentage = ((completed_today_count / total_tasks_count) * 100) if total_tasks_count > 0 else 0
    # --- FIN DE LA NUEVA LÓGICA ---

    context = {
        'focus_tasks': focus_tasks,
        'other_tasks': other_tasks,
        'today_date': today,
        'total_tasks_count': total_tasks_count,
        'completed_today_count': completed_today_count,
        'progress_percentage': int(progress_percentage),
    }
    return render(request, 'gestion/today.html', context)


# VISTA PARA MARCAR/DESMARCAR UNA TAREA CON LA ESTRELLA (⭐)
@login_required
def toggle_task_focus_view(request, pk):
    task = get_object_or_404(Task, pk=pk, assignee=request.user)
    
    # Cambiamos el estado: si está en focus lo quitamos, y viceversa
    task.is_focus = not task.is_focus
    task.save()
    
    # Redirigimos al usuario a la página de donde vino
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@login_required
def weekly_planner_view(request):
    today = date.today()
    start_of_next_week = today + timedelta(days=-today.weekday(), weeks=1)
    end_of_next_week = start_of_next_week + timedelta(days=6)

    # 1. Obtenemos TODAS las tareas relevantes para la próxima semana
    tasks_for_week = Task.objects.filter(
        assignee=request.user,
        status__in=['pending', 'in_progress'],
        due_date__date__range=[start_of_next_week, end_of_next_week]
    ).order_by('due_date')

    # 2. Separamos las tareas: las que no tienen fecha planificada van a la lista inicial
    unplanned_tasks = tasks_for_week.filter(planned_date__isnull=True)

    # 3. Preparamos las columnas de los días, cada una con sus tareas ya planificadas
    week_days_with_tasks = []
    for i in range(7):
        current_day = start_of_next_week + timedelta(days=i)
        # Buscamos las tareas que ya han sido asignadas a este día
        tasks_for_this_day = tasks_for_week.filter(planned_date=current_day)
        week_days_with_tasks.append((current_day, tasks_for_this_day))

    context = {
        'unplanned_tasks': unplanned_tasks,
        'week_days_with_tasks': week_days_with_tasks,
        'start_of_next_week': start_of_next_week,
        'end_of_next_week': end_of_next_week,
    }
    return render(request, 'gestion/weekly_planner.html', context)



@login_required
def update_planned_date_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            task_id = data.get('task_id')
            new_date = data.get('new_date')
            
            task = Task.objects.get(pk=task_id, assignee=request.user)
            task.planned_date = new_date
            task.save()
            
            return JsonResponse({'status': 'ok', 'message': 'Fecha actualizada.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)



# VISTA PARA LA PÁGINA DE LA BANDEJA DE ENTRADA
@login_required
def inbox_view(request):
    items = InboxItem.objects.filter(user=request.user, is_processed=False)
    workspaces = Workspace.objects.filter(user=request.user)
    
    # --- LÍNEA CORREGIDA ---
    # Antes, la línea intentaba un filtro complejo e incorrecto.
    # Ahora, simplemente obtenemos todos los clientes, que es lo que necesitamos.
    all_clients = Client.objects.all()

    context = {
        'items': items,
        'workspaces': workspaces,
        'all_clients': all_clients,
    }
    return render(request, 'gestion/inbox.html', context)

# VISTA/API PARA LA CAPTURA RÁPIDA
@login_required
def add_to_inbox_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            description = data.get('description')
            if description:
                InboxItem.objects.create(user=request.user, description=description)
                return JsonResponse({'status': 'ok', 'message': 'Idea capturada.'})
            else:
                return JsonResponse({'status': 'error', 'message': 'La descripción no puede estar vacía.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)



@login_required
def process_inbox_item_view(request, pk):
    item = get_object_or_404(InboxItem, pk=pk, user=request.user)

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            action = data.get('action')

            # --- LÓGICA PARA CONVERTIR A TAREA (ya existente) ---
            if action == 'to_task':
                project_id = data.get('project_id')
                if not project_id:
                    return JsonResponse({'status': 'error', 'message': 'Se requiere un proyecto.'}, status=400)

                Task.objects.create(
                    assignee=request.user,
                    title=item.description[:255],
                    project_id=project_id,
                )

            # --- NUEVA LÓGICA PARA CONVERTIR A PROYECTO ---
            elif action == 'to_project':
                workspace_id = data.get('workspace_id')
                client_id = data.get('client_id')
                if not workspace_id or not client_id:
                    return JsonResponse({'status': 'error', 'message': 'Se requiere un Espacio de Trabajo y un Cliente.'}, status=400)

                Project.objects.create(
                    workspace_id=workspace_id,
                    client_id=client_id,
                    name=item.description[:255],
                    description=item.description, # Usamos la descripción completa aquí
                    start_date=date.today(), # Ponemos la fecha de hoy por defecto
                    due_date=date.today() + timedelta(days=14) # Y una fecha de entrega en 2 semanas
                )

            # --- NUEVA LÓGICA PARA DESCARTAR ---
            elif action == 'delete':
                item.delete()
                return JsonResponse({'status': 'ok', 'message': 'Item descartado.'})

            else:
                 return JsonResponse({'status': 'error', 'message': 'Acción no válida.'}, status=400)

            # Si no fue 'delete', marcamos como procesado
            if action != 'delete':
                item.is_processed = True
                item.save()

            return JsonResponse({'status': 'ok', 'message': f'Item procesado como {action}.'})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)



@login_required
def workspace_detail_view(request, pk):
    workspace = get_object_or_404(Workspace, pk=pk, user=request.user)
    
    # Por ahora, nos enfocamos en la lógica para la Universidad
    if workspace.name == "Universidad":
        semesters = Semester.objects.filter(user=request.user).order_by('-start_date')
        
        context = {
            'workspace': workspace,
            'semesters': semesters,
        }
        # Renderizamos una plantilla específica para la universidad
        return render(request, 'gestion/workspace_university_dashboard.html', context)

    # En el futuro, aquí podríamos añadir lógica para otros workspaces
    # if workspace.name == "Empresas":
    #     return redirect('project-list') # Por ejemplo

    # Si no es un workspace especial, por ahora redirigimos al dashboard principal
    return redirect('dashboard')


@login_required
def semester_detail_view(request, pk):
    semester = get_object_or_404(Semester, pk=pk, user=request.user)
    # Obtenemos todas las materias de este semestre, ordenadas por nombre
    subjects = semester.subjects.all().order_by('name')
    
    context = {
        'semester': semester,
        'subjects': subjects,
    }
    return render(request, 'gestion/semester_detail.html', context)




@login_required
def subject_detail_view(request, pk):
    subject = get_object_or_404(Subject, pk=pk, semester__user=request.user)
    notes = subject.notes.all().order_by('-created_at')
    exams = subject.exams.all().order_by('exam_date')
    
    context = {
        'subject': subject,
        'notes': notes,
        'exams': exams,
    }
    return render(request, 'gestion/subject_detail.html', context)


# --- VISTAS PARA LA GESTIÓN DE APUNTES ---

@login_required
def note_create_view(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, semester__user=request.user)
    if request.method == 'POST':
        
        form = NoteForm(request.POST, request.FILES)
        if form.is_valid():
            note = form.save(commit=False)
            note.user = request.user
            note.subject = subject
            note.save()
            return redirect('subject-detail', pk=subject.pk)
    else:
        form = NoteForm()
    return render(request, 'gestion/note_form.html', {'form': form, 'subject': subject})

@login_required
def note_detail_view(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    return render(request, 'gestion/note_detail.html', {'note': note})

@login_required
def note_edit_view(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        # 👇 Añadimos request.FILES aquí también 👇
        form = NoteForm(request.POST, request.FILES, instance=note)
        if form.is_valid():
            form.save()
            return redirect('note-detail', pk=note.pk)
    else:
        form = NoteForm(instance=note)
    return render(request, 'gestion/note_form.html', {'form': form, 'note': note})

@login_required
def note_delete_view(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    subject_pk = note.subject.pk
    if request.method == 'POST':
        note.delete()
        return redirect('subject-detail', pk=subject_pk)
    return render(request, 'gestion/note_confirm_delete.html', {'note': note})