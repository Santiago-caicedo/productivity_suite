# gestion/admin.py
from django.contrib import admin
from .models import Company, Client, Project, Task

# Personalización del Admin para una mejor visualización

class TaskInline(admin.TabularInline):
    model = Task
    extra = 1 # Muestra un campo extra para añadir una tarea directamente desde el proyecto

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'client', 'status', 'start_date', 'due_date')
    list_filter = ('status', 'client__company')
    search_fields = ('name', 'client__name')
    inlines = [TaskInline] # Permite ver y añadir tareas dentro de la página del proyecto

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'contact_person', 'contact_email')
    list_filter = ('company',)
    search_fields = ('name', 'company__name')

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'status', 'priority', 'due_date', 'assignee')
    list_filter = ('status', 'priority', 'project__client__company')
    search_fields = ('title', 'project__name')