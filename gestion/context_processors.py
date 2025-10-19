# gestion/context_processors.py

from .models import Notification, Workspace # <-- Importa Workspace

def notifications_context(request):
    # Esta función ya existe, la dejamos como está
    if request.user.is_authenticated:
        unread_notifications = request.user.notifications.filter(is_read=False)
        return {
            'unread_notifications': unread_notifications,
            'unread_notifications_count': unread_notifications.count(),
        }
    return {}

# 👇 AÑADE ESTA NUEVA FUNCIÓN 👇
def workspaces_context(request):
    """
    Proporciona la lista de workspaces del usuario a todos los templates.
    """
    if request.user.is_authenticated:
        workspaces = request.user.workspaces.all().order_by('name')
        return {'workspaces': workspaces}
    return {}