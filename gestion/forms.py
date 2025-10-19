# gestion/forms.py (nuevo archivo)
from django import forms
from .models import Client, Company, Note, Project, Task


class TaskCreateForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'due_date', 'priority']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Diseñar el mockup inicial'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Añadir más detalles...'}),
            'due_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
        }

class TaskEditForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'due_date', 'priority', 'assignee']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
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


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Vado Systems S.A.S.'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }
        labels = {
            'name': 'Nombre de la Compañía',
            'description': 'Descripción o notas',
        }


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['company', 'name', 'contact_person', 'contact_email']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Laboratorios Smart'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Dra. Ana María'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@correo.com'}),
        }
        labels = {
            'company': '¿A qué compañía pertenece este cliente?',
            'name': 'Nombre del Cliente',
            'contact_person': 'Persona de Contacto',
            'contact_email': 'Email de Contacto',
        }


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content', 'attachment']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título del apunte'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Escribe tus notas aquí (opcional)...'}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'title': 'Título',
            'content': 'Contenido',
        }