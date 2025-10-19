# gestion/models.py

from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# Entidad 1: Una de TUS empresas o emprendimientos
class Company(models.Model):
    name = models.CharField(max_length=200, unique=True, verbose_name="Nombre de la Compañía")
    description = models.TextField(blank=True, null=True, verbose_name="Descripción")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Compañía"
        verbose_name_plural = "Compañías"

    def __str__(self):
        return self.name

# Entidad 2: Un cliente de una de tus compañías
class Client(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="clients", verbose_name="Pertenece a la Compañía")
    name = models.CharField(max_length=200, verbose_name="Nombre del Cliente")
    contact_person = models.CharField(max_length=200, blank=True, verbose_name="Persona de Contacto")
    contact_email = models.EmailField(blank=True, verbose_name="Email de Contacto")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return f"{self.name} ({self.company.name})"

class Workspace(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workspaces')
    name = models.CharField(max_length=100, verbose_name="Nombre del Espacio")
    icon = models.CharField(max_length=50, blank=True, null=True, verbose_name="Ícono (ej: 🎓)") # Para usar con Bootstrap Icons o Emojis
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Espacio de Trabajo"
        verbose_name_plural = "Espacios de Trabajo"

    def __str__(self):
        return self.name

# Entidad 3: Un proyecto para un cliente
class Project(models.Model):
    STATUS_CHOICES = [
        ('planning', 'Planificación'),
        ('active', 'Activo'),
        ('completed', 'Completado'),
        ('on_hold', 'En Pausa'),
    ]

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name='projects', null=True, blank=True, verbose_name="Espacio de Trabajo")
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="projects", verbose_name="Cliente")
    name = models.CharField(max_length=255, verbose_name="Nombre del Proyecto")
    description = models.TextField(verbose_name="Descripción Detallada")
    start_date = models.DateField(verbose_name="Fecha de Inicio")
    due_date = models.DateField(verbose_name="Fecha de Entrega")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning', verbose_name="Estado")
    assignees = models.ManyToManyField(User, related_name="projects", blank=True, verbose_name="Asignado a")

    class Meta:
        verbose_name = "Proyecto"
        verbose_name_plural = "Proyectos"

    def __str__(self):
        return self.name


# 3. NUEVO MODELO: El Inbox Universal para capturar ideas rápidamente
class InboxItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='inbox_items')
    description = models.TextField(verbose_name="Descripción")
    is_processed = models.BooleanField(default=False, verbose_name="Procesado")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Elemento de Bandeja de Entrada"
        verbose_name_plural = "Elementos de Bandeja de Entrada"

    def __str__(self):
        return self.description[:50]

# Entidad 4: Una tarea dentro de un proyecto
class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('critical', 'Crítica'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completada'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks", verbose_name="Proyecto")
    title = models.CharField(max_length=255, verbose_name="Título de la Tarea")
    description = models.TextField(blank=True, null=True, verbose_name="Descripción")
    due_date = models.DateTimeField(verbose_name="Fecha y Hora Límite", null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Estado")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium', verbose_name="Prioridad")
    is_focus = models.BooleanField(default=False, verbose_name="Enfoque Hoy")
    assignee = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks", verbose_name="Responsable")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de Finalización")
    planned_date = models.DateField(null=True, blank=True, verbose_name="Fecha Planificada")
    
    class Meta:
        verbose_name = "Tarea"
        verbose_name_plural = "Tareas"
        ordering = ['due_date']

    def __str__(self):
        return self.title



class Notification(models.Model):
    # A qué usuario pertenece la notificación
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    # El mensaje que se mostrará
    message = models.CharField(max_length=255)
    # Un enlace opcional para ir al recurso relevante (ej. un proyecto)
    link = models.URLField(blank=True, null=True)
    # Para saber si el usuario ya la vio
    is_read = models.BooleanField(default=False)
    # Cuándo se creó la notificación
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at'] # Las más nuevas primero
        verbose_name = "Notificación"
        verbose_name_plural = "Notificaciones"

    def __str__(self):
        return self.message


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    weekly_task_goal = models.PositiveIntegerField(default=10)

    def __str__(self):
        return f'Perfil de {self.user.username}'


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        # Si el usuario es nuevo, crea el perfil
        Profile.objects.create(user=instance)
    else:
        # Si el usuario ya existe, intenta guardar su perfil.
        # Si no tiene uno (por alguna razón), créalo.
        try:
            instance.profile.save()
        except Profile.DoesNotExist:
            Profile.objects.create(user=instance)



# ==============================================================================
# INICIO DE LOS MODELOS DEL ESPACIO DE TRABAJO "UNIVERSIDAD"
# ==============================================================================

class Semester(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='semesters')
    name = models.CharField(max_length=100, verbose_name="Nombre del Semestre (ej: 2025-02)")
    start_date = models.DateField(verbose_name="Fecha de Inicio")
    end_date = models.DateField(verbose_name="Fecha de Fin")

    class Meta:
        verbose_name = "Semestre"
        verbose_name_plural = "Semestres"

    def __str__(self):
        return self.name

class Subject(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=200, verbose_name="Nombre de la Materia")
    professor = models.CharField(max_length=200, blank=True, verbose_name="Profesor")

    class Meta:
        verbose_name = "Materia"
        verbose_name_plural = "Materias"

    def __str__(self):
        return self.name

class Note(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notes')
    # Una nota puede pertenecer a una materia O a un proyecto. ¡Es un modelo reutilizable!
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='notes', null=True, blank=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='notes', null=True, blank=True)
    title = models.CharField(max_length=255, verbose_name="Título")
    content = models.TextField(verbose_name="Contenido", blank=True)
    attachment = models.FileField(upload_to='notes_attachments/', null=True, blank=True, verbose_name="Archivo Adjunto")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Apunte"
        verbose_name_plural = "Apuntes"

    def __str__(self):
        return self.title

class Exam(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(max_length=255, verbose_name="Título del Examen (ej: Parcial 1)")
    exam_date = models.DateTimeField(verbose_name="Fecha y Hora del Examen")
    grade = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Calificación")

    class Meta:
        verbose_name = "Examen"
        verbose_name_plural = "Exámenes"

    def __str__(self):
        return self.title