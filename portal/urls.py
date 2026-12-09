from django.urls import path
from . import views

urlpatterns = [
    path('', views.vista_portal, name='vista_portal'),
    path('iniciar-sesion/', views.vista_inicio_sesion, name='vista_inicio_sesion'),
    path('exito/', views.vista_exito, name='vista_exito'),
    path('terminos/', views.vista_terminos, name='vista_terminos'),
    path('eliminar-datos/', views.eliminar_datos_turista, name='eliminar_datos_turista'),

    path('api/registrar/', views.registrar_turista, name='registrar_turista'),
    path(
        'api/turistas/eliminacion/',
        views.solicitar_eliminacion_turista,
        name='solicitar_eliminacion_turista',
    ),
    path('api/turistas/administrador/', views.panel_administrador, name='panel_administrador'),
    path('api/turistas/administrador/json/', views.ver_json_turistas, name='ver_json_turistas'),
    path(
        'api/turistas/administrador/descargar/',
        views.descargar_json_turistas,
        name='descargar_json_turistas',
    ),
    path(
        'api/turistas/administrador/eliminaciones/descargar/',
        views.descargar_solicitudes_eliminacion,
        name='descargar_solicitudes_eliminacion',
    ),
    path(
        'api/turistas/administrador/graficos/',
        views.ver_graficos_turistas,
        name='ver_graficos_turistas',
    ),
]
