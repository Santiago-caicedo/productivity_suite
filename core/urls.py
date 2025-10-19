# core/urls.py
from django.contrib import admin
from django.urls import path, include # <-- Asegúrate de importar 'include'

urlpatterns = [
    path('admin/', admin.site.urls),

    path('cuentas/', include('django.contrib.auth.urls')),
    
    path('', include('gestion.urls')), # <-- Añade esta línea
]
