# gestion/views.py
from django.shortcuts import render
from django.shortcuts import render, get_object_or_404, redirect
from .forms import ProjectForm, TaskForm
from .models import Project, Task
from django.db.models import Count
from django.contrib.auth.decorators import login_required

def dashboard_view(request):
    active_projects = Project.objects.exclude(status='completed')
    context = {
        'projects': active_projects,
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


def project_detail_view(request, pk):
    # Obtenemos el proyecto específico o mostramos un error 404 si no existe
    project = get_object_or_404(Project, pk=pk)
    
    # Si el formulario de nueva tarea es enviado...
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            # Crea el objeto tarea pero no lo guardes en la BD todavía
            task = form.save(commit=False)
            # Asigna el proyecto actual a la tarea
            task.project = project
            # Ahora sí, guarda la tarea en la BD
            task.save()
            # Redirige a la misma página para ver la nueva tarea en la lista
            return redirect('project-detail', pk=project.pk)
    else:
        # Si es una petición GET, solo muestra un formulario vacío
        form = TaskForm()

    # Obtenemos todas las tareas asociadas a este proyecto
    tasks = project.tasks.all()
    
    context = {
        'project': project,
        'tasks': tasks,
        'form': form, # Pasamos el formulario al template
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
    
    # Si el método es POST, el usuario envió el formulario editado
    if request.method == 'POST':
        # Pasamos 'instance=task' para decirle al formulario que estamos editando un objeto existente
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save() # Guardamos los cambios
            # Redirigimos de vuelta a la página del proyecto
            return redirect('project-detail', pk=task.project.pk)
    # Si es GET, mostramos el formulario con los datos actuales de la tarea
    else:
        form = TaskForm(instance=task)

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