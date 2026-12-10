from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import user_passes_test
from django.conf import settings
from django.utils import timezone
import json
from collections import Counter

from .forms import (
    FormularioInicioSesion,
    FormularioPortal,
    FormularioSolicitudEliminacion,
)
from .models import SolicitudEliminacion, Turista


def obtener_ip_cliente(request):
    """Obtiene la IP del visitante."""
    reenviado = request.META.get('HTTP_X_FORWARDED_FOR')
    if reenviado:
        return reenviado.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def es_administrador(usuario):
    """True si es staff o superusuario activo."""
    return (
        usuario.is_authenticated
        and usuario.is_active
        and (usuario.is_staff or usuario.is_superuser)
    )


def serializar_turistas(consulta=None):
    """Convierte turistas a lista de diccionarios (JSON)."""
    if consulta is None:
        consulta = Turista.objects.all().order_by('-fecha_registro')
    return [
        {
            'id': t.id,
            'email': t.email,
            'genero': t.genero,
            'edad': t.edad,
            'pais': t.pais,
            'pais_otro': t.pais_otro,
            'region': t.region,
            'motivo_visita': t.motivo_visita,
            'acepta_terminos': t.acepta_terminos,
            'fecha_registro': t.fecha_registro.isoformat() if t.fecha_registro else None,
            'direccion_ip': t.direccion_ip,
        }
        for t in consulta
    ]


# ---------------------------------------------------------------------------
# Portal HTML
# ---------------------------------------------------------------------------

def vista_portal(request):
    """Portal de registro. También registra solicitudes de eliminación."""
    mensaje_borrar = None
    tipo_borrar = None

    # --- Eliminar datos por correo (mismo template) ---
    if request.method == 'POST' and request.POST.get('accion') == 'eliminar_datos':
        correo = (request.POST.get('correo') or '').strip().lower()
        if not correo or '@' not in correo:
            mensaje_borrar = 'Ingresa un correo electrónico válido.'
            tipo_borrar = 'error'
        else:
            SolicitudEliminacion.objects.create(
                correo=correo,
                direccion_ip=obtener_ip_cliente(request),
            )
            mensaje_borrar = (
                f'Tu solicitud para eliminar los datos asociados a {correo} '
                'ha quedado registrada.'
            )
            tipo_borrar = 'ok'
        return render(request, 'portal/portal.html', {
            'form': FormularioPortal(),
            'mensaje_borrar': mensaje_borrar,
            'tipo_borrar': tipo_borrar,
        })

    # --- Registro normal ---
    if request.method == 'POST':
        formulario = FormularioPortal(request.POST)
        if formulario.is_valid():
            turista = formulario.save(commit=False)
            turista.direccion_ip = obtener_ip_cliente(request)
            turista.save()
            request.session['registro_completado'] = True
            return redirect('vista_inicio_sesion')
    else:
        formulario = FormularioPortal()

    return render(request, 'portal/portal.html', {
        'form': formulario,
        'mensaje_borrar': mensaje_borrar,
        'tipo_borrar': tipo_borrar,
    })


def vista_inicio_sesion(request):
    """Valida el correo registrado antes de mostrar los datos WiFi."""
    formulario = FormularioInicioSesion(request.POST or None)
    if request.method == 'POST' and formulario.is_valid():
        email = formulario.cleaned_data['email']
        if Turista.objects.filter(email__iexact=email).exists():
            return redirect('vista_exito')
        formulario.add_error(
            'email',
            'No encontramos ese correo. Regístrate para continuar.',
        )

    registro_completado = request.session.pop('registro_completado', False)
    return render(request, 'portal/iniciar_sesion.html', {
        'form': formulario,
        'registro_completado': registro_completado,
    })


def vista_exito(request):
    """Muestra nombre de red y contraseña WiFi."""
    return render(request, 'portal/exito.html', {
        'nombre_red_wifi': getattr(settings, 'NOMBRE_RED_WIFI', 'Casablanca_Invitados'),
        'contrasena_wifi': getattr(settings, 'CONTRASENA_WIFI', 'Bienvenido2026'),
    })


def vista_terminos(request):
    """Términos y condiciones."""
    return render(request, 'portal/terminos.html')


# ---------------------------------------------------------------------------
# API pública de registro
# ---------------------------------------------------------------------------

@csrf_exempt
@require_http_methods(['POST'])
def registrar_turista(request):
    """POST /api/registrar/ — registro público por JSON."""
    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({'ok': False, 'error': 'JSON inválido'}, status=400)

    formulario = FormularioPortal(datos)
    if formulario.is_valid():
        turista = formulario.save(commit=False)
        turista.direccion_ip = obtener_ip_cliente(request)
        turista.save()
        return JsonResponse(
            {
                'ok': True,
                'mensaje': 'Registro exitoso',
                'id': turista.id,
                'email': turista.email,
            },
            status=201,
        )

    return JsonResponse(
        {'ok': False, 'error': 'Datos inválidos', 'errores': formulario.errors},
        status=400,
    )


@csrf_exempt
@require_http_methods(['POST'])
def solicitar_eliminacion_turista(request):
    """POST /api/turistas/eliminacion/ — registra una solicitud por JSON."""
    try:
        datos = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({'ok': False, 'error': 'JSON inválido'}, status=400)

    if not isinstance(datos, dict):
        return JsonResponse(
            {'ok': False, 'error': 'El cuerpo debe ser un objeto JSON'},
            status=400,
        )

    formulario = FormularioSolicitudEliminacion(datos)
    if not formulario.is_valid():
        return JsonResponse(
            {
                'ok': False,
                'error': 'Datos inválidos',
                'errores': formulario.errors,
            },
            status=400,
        )

    solicitud = SolicitudEliminacion.objects.create(
        correo=formulario.cleaned_data['correo'],
        direccion_ip=obtener_ip_cliente(request),
    )
    return JsonResponse(
        {
            'ok': True,
            'mensaje': 'Solicitud de eliminación registrada',
            'id': solicitud.id,
            'correo': solicitud.correo,
        },
        status=201,
    )


# ---------------------------------------------------------------------------
# Panel administrador
# ---------------------------------------------------------------------------

def panel_administrador(request):
    """
    /api/turistas/administrador/
    Login con superusuario; luego opciones ver/descargar JSON.
    """
    # Cerrar sesión (botón del panel)
    if request.method == 'POST' and request.POST.get('cerrar_sesion_adm'):
        logout(request)
        return redirect('panel_administrador')

    if es_administrador(request.user):
        total = Turista.objects.count()
        return render(request, 'portal/api_admin.html', {
            'usuario': request.user.username,
            'total': total,
        })

    error = None
    if request.method == 'POST':
        usuario = request.POST.get('username', '').strip()
        contrasena = request.POST.get('password', '')
        user = authenticate(request, username=usuario, password=contrasena)
        if user is not None and user.is_active and (user.is_staff or user.is_superuser):
            login(request, user)
            return redirect('panel_administrador')
        error = 'Usuario o contraseña incorrectos, o no tienes permisos de administrador.'

    return render(request, 'portal/api_login.html', {
        'error': error,
    })


@user_passes_test(es_administrador, login_url='/api/turistas/administrador/')
@require_http_methods(['GET'])
def ver_json_turistas(request):
    """GET — listado JSON de turistas (requiere admin)."""
    datos = serializar_turistas()
    return JsonResponse({
        'ok': True,
        'total': len(datos),
        'datos': datos,
    })


@user_passes_test(es_administrador, login_url='/api/turistas/administrador/')
@require_http_methods(['GET'])
def descargar_json_turistas(request):
    """GET — descarga archivo JSON de turistas."""
    datos = serializar_turistas()
    contenido = json.dumps(
        {'ok': True, 'total': len(datos), 'datos': datos},
        ensure_ascii=False,
        indent=2,
    )
    respuesta = HttpResponse(contenido, content_type='application/json; charset=utf-8')
    respuesta['Content-Disposition'] = 'attachment; filename="turistas_casablanca.json"'
    return respuesta


@user_passes_test(es_administrador, login_url='/api/turistas/administrador/')
@require_http_methods(['GET'])
def descargar_solicitudes_eliminacion(request):
    """GET — descarga solicitudes de eliminación como archivo JavaScript."""
    solicitudes = [
        {
            'id': solicitud.id,
            'correo': solicitud.correo,
            'fecha_solicitud': solicitud.fecha_solicitud.isoformat(),
            'direccion_ip': solicitud.direccion_ip,
            'procesada': solicitud.procesada,
        }
        for solicitud in SolicitudEliminacion.objects.all()
    ]
    contenido = 'window.solicitudesEliminacion = '
    contenido += json.dumps(solicitudes, ensure_ascii=False, indent=2)
    contenido += ';\n'

    respuesta = HttpResponse(
        contenido,
        content_type='application/javascript; charset=utf-8',
    )
    respuesta['Content-Disposition'] = (
        'attachment; filename="solicitudes_eliminacion.js"'
    )
    return respuesta


@user_passes_test(es_administrador, login_url='/api/turistas/administrador/')
@require_http_methods(['GET'])
def ver_graficos_turistas(request):
    """GET — gráficos % por género, motivo de visita y rango etario."""
    turistas = list(Turista.objects.all())
    total = len(turistas)

    def porcentajes(contador, etiquetas_orden):
        """Lista de {etiqueta, cantidad, porcentaje} en el orden dado."""
        resultado = []
        for clave, etiqueta in etiquetas_orden:
            cantidad = contador.get(clave, 0)
            pct = round((cantidad / total) * 100, 1) if total else 0
            resultado.append({
                'etiqueta': etiqueta,
                'cantidad': cantidad,
                'porcentaje': pct,
            })
        return resultado

    # Género
    cont_genero = Counter(t.genero for t in turistas)
    datos_genero = porcentajes(
        cont_genero,
        list(Turista.OPCIONES_GENERO),
    )

    # País de origen; conserva el nombre ingresado para la opción "Otro".
    nombres_paises = dict(Turista.OPCIONES_PAIS)
    cont_pais = Counter(
        (
            turista.pais_otro.strip()
            if turista.pais == 'OT' and turista.pais_otro.strip()
            else nombres_paises.get(turista.pais, 'Sin país')
        )
        for turista in turistas
    )
    datos_pais = [
        {
            'etiqueta': etiqueta,
            'cantidad': cantidad,
            'porcentaje': round((cantidad / total) * 100, 1) if total else 0,
        }
        for etiqueta, cantidad in sorted(
            cont_pais.items(),
            key=lambda item: (-item[1], item[0].casefold()),
        )
    ]

    # Motivo de visita
    cont_motivo = Counter(t.motivo_visita for t in turistas)
    datos_motivo = porcentajes(
        cont_motivo,
        list(Turista.OPCIONES_MOTIVO_VISITA),
    )

    turistas_chilenos = [t for t in turistas if t.pais == 'CL']
    cont_region = Counter(t.region for t in turistas_chilenos)
    datos_region = [
        {
            'etiqueta': etiqueta,
            'cantidad': cont_region.get(clave, 0),
            'porcentaje': round(
                (cont_region.get(clave, 0) / len(turistas_chilenos)) * 100,
                1,
            ) if turistas_chilenos else 0,
        }
        for clave, etiqueta in Turista.OPCIONES_REGION_CHILE
    ]
    sin_region = cont_region.get('', 0)
    if sin_region:
        datos_region.append({
            'etiqueta': 'Sin región registrada',
            'cantidad': sin_region,
            'porcentaje': round((sin_region / len(turistas_chilenos)) * 100, 1),
        })

    # Rangos de edad: <10, 10-19, 20-29, ... 60+
    def rango_edad(edad):
        if edad is None:
            return 'desconocido'
        if edad < 10:
            return 'menor_10'
        if edad >= 60:
            return '60_mas'
        inicio = (edad // 10) * 10
        return f'{inicio}_{inicio + 9}'

    cont_edad = Counter(rango_edad(t.edad) for t in turistas)
    orden_edad = [
        ('menor_10', 'Menor a 10'),
        ('10_19', '10-19'),
        ('20_29', '20-29'),
        ('30_39', '30-39'),
        ('40_49', '40-49'),
        ('50_59', '50-59'),
        ('60_mas', '60 o más'),
    ]
    datos_edad = porcentajes(cont_edad, orden_edad)

    nombres_meses = [
        'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
    ]
    cont_meses = Counter(
        timezone.localtime(turista.fecha_registro).month
        for turista in turistas
        if turista.fecha_registro
    )
    datos_mes = [
        {
            'etiqueta': nombre,
            'cantidad': cont_meses.get(numero, 0),
        }
        for numero, nombre in enumerate(nombres_meses, start=1)
    ]

    return render(request, 'portal/api_graficos.html', {
        'usuario': request.user.username,
        'total': total,
        'datos_genero': datos_genero,
        'datos_pais': datos_pais,
        'datos_motivo': datos_motivo,
        'datos_edad': datos_edad,
        'datos_region': datos_region,
        'datos_mes': datos_mes,
        'total_chilenos': len(turistas_chilenos),
        # JSON para Chart.js
        'json_genero_etiquetas': json.dumps([d['etiqueta'] for d in datos_genero]),
        'json_genero_valores': json.dumps([d['porcentaje'] for d in datos_genero]),
        'json_motivo_etiquetas': json.dumps([d['etiqueta'] for d in datos_motivo]),
        'json_motivo_valores': json.dumps([d['porcentaje'] for d in datos_motivo]),
        'json_edad_etiquetas': json.dumps([d['etiqueta'] for d in datos_edad]),
        'json_edad_valores': json.dumps([d['porcentaje'] for d in datos_edad]),
        'json_region_etiquetas': json.dumps([d['etiqueta'] for d in datos_region]),
        'json_region_valores': json.dumps([d['cantidad'] for d in datos_region]),
        'json_mes_etiquetas': json.dumps([d['etiqueta'] for d in datos_mes]),
        'json_mes_valores': json.dumps([d['cantidad'] for d in datos_mes]),
    })



def eliminar_datos_turista(request):
    """Muestra el formulario y guarda las solicitudes de eliminación."""
    mensaje = None
    tipo = None

    if request.method == 'POST':
        correo = (request.POST.get('correo') or '').strip().lower()
        if not correo or '@' not in correo:
            mensaje = 'Ingresa un correo electrónico válido.'
            tipo = 'error'
        else:
            SolicitudEliminacion.objects.create(
                correo=correo,
                direccion_ip=obtener_ip_cliente(request),
            )
            mensaje = 'Tu solicitud de eliminación quedó registrada.'
            tipo = 'ok'

    return render(request, 'portal/eliminar_datos.html', {
        'mensaje': mensaje,
        'tipo': tipo,
    })

