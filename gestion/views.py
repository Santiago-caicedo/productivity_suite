# gestion/views.py
from django.shortcuts import render
from .models import Project
from django.db.models import Count

def dashboard_view(request):
    # Obtenemos los proyectos que no están completados
    active_projects = Project.objects.exclude(status='completed')

    # Creamos un contexto para pasar los datos al template
    context = {
        'projects': active_projects,
        'total_projects': active_projects.count()
    }
    
    # Renderizamos el template con los datos
    return render(request, 'gestion/dashboard.html', context)