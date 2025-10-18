# gestion/forms.py (nuevo archivo)
from django import forms
from .models import Project, Task

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'due_date', 'priority', 'assignee']
        
        # Añadimos widgets para que se vea genial con Bootstrap
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Diseñar el mockup inicial'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'due_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'assignee': forms.Select(attrs={'class': 'form-select'}),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        # Seleccionamos los campos que el usuario debe rellenar
        fields = ['client', 'name', 'description', 'start_date', 'due_date']

        # Añadimos widgets y clases de Bootstrap para que se vea profesional
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Desarrollo de la nueva App móvil'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
        # Etiquetas en español para el formulario
        labels = {
            'client': '¿Para qué cliente es este proyecto?',
            'name': 'Nombre del Proyecto',
            'description': 'Descripción detallada del Proyecto',
            'start_date': 'Fecha de Inicio',
            'due_date': 'Fecha de Entrega Estimada',
        }