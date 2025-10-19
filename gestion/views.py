# gestion/views.py
from django.shortcuts import render, get_object_or_404, redirect
from .forms import ClientForm, CompanyForm, ProjectForm, TaskCreateForm, TaskEditForm
from .models import Client, Company, Notification, Project, Task
from django.db.models import Count
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views import generic
from django.urls import reverse
from datetime import datetime, timedelta

@login_required
def dashboard_view(request):
    # --- Métricas para las tarjetas ---
    
    # 1. Proyectos activos (no completados)
    active_projects = Project.objects.exclude(status='completed')
    
    # 2. Tareas pendientes asignadas al usuario
    pending_tasks_count = Task.objects.filter(
        assignee=request.user, 
        status__in=['pending', 'in_progress']
    ).count()

    # 3. Tareas que vencen en los próximos 7 días
    today = datetime.now().date()
    next_week = today + timedelta(days=7)
    tasks_due_soon_count = Task.objects.filter(
        assignee=request.user,
        status__in=['pending', 'in_progress'],
        due_date__range=[today, next_week]
    ).count()

    # --- Datos para el gráfico ---
    
    # 4. Agregación de proyectos por estado
    projects_by_status = Project.objects.values('status').annotate(count=Count('id'))
    
    # Formateamos los datos para que Chart.js los entienda
    status_labels = [item['status'] for item in projects_by_status]
    status_data = [item['count'] for item in projects_by_status]

    context = {
        'projects': active_projects,
        'active_projects_count': active_projects.count(),
        'pending_tasks_count': pending_tasks_count,
        'tasks_due_soon_count': tasks_due_soon_count,
        'status_labels': status_labels,
        'status_data': status_data,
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
@login_required # Este decorador asegura que solo usuarios logueados puedan ver esta página
def my_tasks_view(request):
    # Filtramos las tareas donde el 'assignee' es el usuario actual
    # y que no estén completadas. Las ordenamos por fecha límite.
    tasks = Task.objects.filter(assignee=request.user, status__in=['pending', 'in_progress']).order_by('due_date')
    
    context = {
        'tasks': tasks
    }
    return render(request, 'gestion/my_tasks.html', context)


@login_required
def toggle_task_status_view(request, pk):
    # Obtenemos la tarea que se quiere modificar
    task = get_object_or_404(Task, pk=pk)

    # Cambiamos el estado: si está completada la ponemos pendiente, y viceversa
    if task.status == 'completed':
        task.status = 'pending'
    else:
        task.status = 'completed'
    
    task.save() # Guardamos el cambio en la base de datos

    # Redirigimos de vuelta a la página de detalle del proyecto
    return redirect('project-detail', pk=task.project.pk)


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

@login_required
def client_create_view(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('client-list')
    else:
        form = ClientForm()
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