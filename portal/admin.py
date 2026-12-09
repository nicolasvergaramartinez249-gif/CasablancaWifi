from django.contrib import admin
from .models import SolicitudEliminacion, Turista


@admin.register(Turista)
class TuristaAdmin(admin.ModelAdmin):
    list_display = (
        'email',
        'genero',
        'edad',
        'pais',
        'pais_otro',
        'region',
        'motivo_visita',
        'fecha_registro',
        'direccion_ip',
    )
    list_filter = ('genero', 'pais', 'region', 'motivo_visita', 'fecha_registro')
    search_fields = ('email', 'pais_otro', 'region')
    readonly_fields = ('fecha_registro', 'direccion_ip')
    ordering = ('-fecha_registro',)


@admin.register(SolicitudEliminacion)
class SolicitudEliminacionAdmin(admin.ModelAdmin):
    list_display = ('correo', 'fecha_solicitud', 'direccion_ip', 'procesada')
    list_filter = ('procesada', 'fecha_solicitud')
    search_fields = ('correo', 'direccion_ip')
    readonly_fields = ('fecha_solicitud', 'direccion_ip')
