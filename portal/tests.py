import json
from datetime import datetime

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import SolicitudEliminacion, Turista


class SolicitudEliminacionTests(TestCase):
    def crear_turista(self, email):
        return Turista.objects.create(
            email=email,
            genero='N',
            edad=30,
            pais='CL',
            region='RM',
            motivo_visita='historia',
            acepta_terminos=True,
        )

    def test_formulario_no_solicita_nombre(self):
        response = self.client.get(reverse('vista_portal'))

        self.assertNotContains(response, 'Nombre completo')
        self.assertNotIn('nombre', response.context['form'].fields)

    def test_selector_de_idioma_en_paginas_publicas(self):
        rutas = [
            'vista_portal',
            'vista_inicio_sesion',
            'vista_exito',
            'vista_terminos',
            'eliminar_datos_turista',
        ]

        for ruta in rutas:
            with self.subTest(ruta=ruta):
                response = self.client.get(reverse(ruta))
                self.assertContains(response, 'id="language-toggle"')
                self.assertContains(response, "js/language.js")

    def test_guarda_correo_en_tabla_solicitud_eliminacion(self):
        response = self.client.post(
            reverse('vista_portal'),
            {'accion': 'eliminar_datos', 'correo': 'persona@ejemplo.com'},
        )

        self.assertEqual(response.status_code, 200)
        solicitud = SolicitudEliminacion.objects.get()
        self.assertEqual(solicitud.correo, 'persona@ejemplo.com')
        self.assertFalse(solicitud.procesada)

    def test_api_guarda_solicitud_de_eliminacion(self):
        response = self.client.post(
            reverse('solicitar_eliminacion_turista'),
            data=json.dumps({'correo': ' PERSONA@Ejemplo.com '}),
            content_type='application/json',
            REMOTE_ADDR='192.0.2.10',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['ok'], True)
        solicitud = SolicitudEliminacion.objects.get()
        self.assertEqual(solicitud.correo, 'persona@ejemplo.com')
        self.assertEqual(solicitud.direccion_ip, '192.0.2.10')
        self.assertFalse(solicitud.procesada)

    def test_api_no_guarda_solicitud_con_json_o_correo_invalido(self):
        url = reverse('solicitar_eliminacion_turista')
        casos = [
            ('{', 'application/json'),
            ('[]', 'application/json'),
            (json.dumps({'correo': 'correo-invalido'}), 'application/json'),
            (json.dumps({}), 'application/json'),
        ]

        for data, content_type in casos:
            with self.subTest(data=data):
                response = self.client.post(url, data=data, content_type=content_type)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.json()['ok'])

        self.assertFalse(SolicitudEliminacion.objects.exists())

    def test_admin_descarga_solicitudes_de_eliminacion_como_js(self):
        SolicitudEliminacion.objects.create(
            correo='persona@ejemplo.com',
            direccion_ip='192.0.2.10',
        )
        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@ejemplo.com',
            password='clave-segura',
        )
        self.client.force_login(usuario)

        panel = self.client.get(reverse('panel_administrador'))
        self.assertContains(panel, reverse('descargar_solicitudes_eliminacion'))

        response = self.client.get(reverse('descargar_solicitudes_eliminacion'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/javascript; charset=utf-8')
        self.assertIn('filename="solicitudes_eliminacion.js"', response['Content-Disposition'])
        contenido = response.content.decode('utf-8')
        self.assertTrue(contenido.startswith('window.solicitudesEliminacion = '))
        datos = json.loads(contenido.split(' = ', 1)[1].rstrip(';\n'))
        self.assertEqual(datos[0]['correo'], 'persona@ejemplo.com')
        self.assertEqual(datos[0]['direccion_ip'], '192.0.2.10')
        self.assertFalse(datos[0]['procesada'])

    def test_descarga_solicitudes_de_eliminacion_requiere_administrador(self):
        response = self.client.get(reverse('descargar_solicitudes_eliminacion'))

        self.assertRedirects(
            response,
            reverse('panel_administrador') + '?next=' + reverse('descargar_solicitudes_eliminacion'),
        )

    def test_muestra_opciones_de_motivo_de_visita(self):
        response = self.client.get(reverse('vista_portal'))

        self.assertContains(response, '<option value="historia">Historia</option>', html=True)
        self.assertContains(response, '<option value="gastronomia">Gastronomía</option>', html=True)

    def test_paises_agrupados_por_continente(self):
        response = self.client.get(reverse('vista_portal'))
        contenido = response.content.decode('utf-8')

        self.assertIn('<optgroup label="América">', contenido)
        self.assertIn('<optgroup label="Europa">', contenido)
        self.assertIn('<option value="JP">Japón</option>', contenido)
        self.assertIn('<option value="OT">Otro país no listado</option>', contenido)

    def test_registro_de_chile_exige_region(self):
        response = self.client.post(
            reverse('vista_portal'),
            {
                'email': 'chile@ejemplo.com',
                'genero': 'N',
                'edad': 30,
                'pais': 'CL',
                'motivo_visita': 'historia',
                'acepta_terminos': 'on',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Selecciona tu región de Chile')
        self.assertFalse(Turista.objects.filter(email='chile@ejemplo.com').exists())

    def test_region_de_chile_se_guarda_en_registro(self):
        response = self.client.post(
            reverse('vista_portal'),
            {
                'email': 'chile@ejemplo.com',
                'genero': 'N',
                'edad': 30,
                'pais': 'CL',
                'region': 'RM',
                'motivo_visita': 'historia',
                'acepta_terminos': 'on',
            },
        )

        self.assertRedirects(response, reverse('vista_inicio_sesion'))
        self.assertEqual(Turista.objects.get(email='chile@ejemplo.com').region, 'RM')

    def test_otro_pais_guarda_el_nombre_ingresado(self):
        response = self.client.post(
            reverse('vista_portal'),
            {
                'email': 'islandia@ejemplo.com',
                'genero': 'N',
                'edad': 30,
                'pais': 'OT',
                'pais_otro': 'Islandia',
                'motivo_visita': 'historia',
                'acepta_terminos': 'on',
            },
        )

        self.assertRedirects(response, reverse('vista_inicio_sesion'))
        turista = Turista.objects.get(email='islandia@ejemplo.com')
        self.assertEqual(turista.pais_otro, 'Islandia')
        self.assertEqual(turista.region, '')

    def test_no_guarda_correo_invalido(self):
        response = self.client.post(
            reverse('eliminar_datos_turista'),
            {'correo': 'correo-invalido'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(SolicitudEliminacion.objects.exists())

    def test_iniciar_sesion_con_correo_registrado(self):
        self.crear_turista('persona@ejemplo.com')

        response = self.client.post(
            reverse('vista_inicio_sesion'),
            {'email': 'PERSONA@EJEMPLO.COM'},
        )

        self.assertRedirects(response, reverse('vista_exito'))

    def test_iniciar_sesion_rechaza_correo_no_registrado(self):
        response = self.client.post(
            reverse('vista_inicio_sesion'),
            {'email': 'persona@ejemplo.com'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No encontramos ese correo')

    def test_registro_rechaza_correo_existente_sin_duplicar(self):
        self.crear_turista('persona@ejemplo.com')
        response = self.client.post(
            reverse('vista_portal'),
            {
                'email': 'PERSONA@EJEMPLO.COM',
                'genero': 'N',
                'edad': 30,
                'pais': 'CL',
                'region': 'RM',
                'motivo_visita': 'historia',
                'acepta_terminos': 'on',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Este correo ya está registrado')
        self.assertEqual(Turista.objects.filter(email__iexact='persona@ejemplo.com').count(), 1)

    def test_registro_redirige_a_ingresar_correo(self):
        response = self.client.post(
            reverse('vista_portal'),
            {
                'email': 'nueva@ejemplo.com',
                'genero': 'N',
                'edad': 30,
                'pais': 'CL',
                'region': 'RM',
                'motivo_visita': 'historia',
                'acepta_terminos': 'on',
            },
        )

        self.assertRedirects(response, reverse('vista_inicio_sesion'))

    def test_grafico_muestra_conteo_de_regiones_chilenas(self):
        self.crear_turista('santiago@ejemplo.com')
        Turista.objects.create(
            email='sin-region@ejemplo.com',
            genero='N',
            edad=30,
            pais='CL',
            motivo_visita='historia',
            acepta_terminos=True,
        )
        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@ejemplo.com',
            password='clave-segura',
        )
        self.client.force_login(usuario)

        response = self.client.get(reverse('ver_graficos_turistas'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_chilenos'], 2)
        datos_region = response.context['datos_region']
        santiago = next(dato for dato in datos_region if dato['etiqueta'] == 'Metropolitana de Santiago')
        self.assertEqual(santiago['cantidad'], 1)
        sin_region = next(dato for dato in datos_region if dato['etiqueta'] == 'Sin región registrada')
        self.assertEqual(sin_region['cantidad'], 1)

    def test_grafico_muestra_porcentaje_por_pais_y_nombre_de_otro(self):
        self.crear_turista('chile@ejemplo.com')
        Turista.objects.create(
            email='argentina@ejemplo.com',
            genero='N',
            edad=30,
            pais='AR',
            motivo_visita='historia',
            acepta_terminos=True,
        )
        Turista.objects.create(
            email='islandia@ejemplo.com',
            genero='N',
            edad=30,
            pais='OT',
            pais_otro='Islandia</script><script>alert(1)</script>',
            motivo_visita='historia',
            acepta_terminos=True,
        )
        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@ejemplo.com',
            password='clave-segura',
        )
        self.client.force_login(usuario)

        response = self.client.get(reverse('ver_graficos_turistas'))

        self.assertEqual(response.status_code, 200)
        datos_pais = {
            dato['etiqueta']: dato
            for dato in response.context['datos_pais']
        }
        self.assertEqual(datos_pais['Chile']['cantidad'], 1)
        self.assertEqual(datos_pais['Chile']['porcentaje'], 33.3)
        self.assertEqual(datos_pais['Argentina']['porcentaje'], 33.3)
        nombre_otro = 'Islandia</script><script>alert(1)</script>'
        self.assertEqual(datos_pais[nombre_otro]['porcentaje'], 33.3)
        self.assertContains(response, 'id="graficoPais"')
        self.assertContains(
            response,
            r'\u003C/script\u003E\u003Cscript\u003Ealert(1)\u003C/script\u003E',
        )
        self.assertNotContains(response, nombre_otro)

    def test_grafico_muestra_los_doce_meses_y_sus_cantidades(self):
        turistas = [
            self.crear_turista('enero1@ejemplo.com'),
            self.crear_turista('enero2@ejemplo.com'),
            self.crear_turista('marzo@ejemplo.com'),
        ]
        fechas = [
            datetime(2026, 1, 10),
            datetime(2025, 1, 20),
            datetime(2026, 3, 5),
        ]
        for turista, fecha in zip(turistas, fechas):
            Turista.objects.filter(pk=turista.pk).update(
                fecha_registro=timezone.make_aware(fecha)
            )

        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@ejemplo.com',
            password='clave-segura',
        )
        self.client.force_login(usuario)

        response = self.client.get(reverse('ver_graficos_turistas'))

        self.assertEqual(response.status_code, 200)
        datos_mes = response.context['datos_mes']
        self.assertEqual(len(datos_mes), 12)
        self.assertEqual(datos_mes[0], {'etiqueta': 'Enero', 'cantidad': 2})
        self.assertEqual(datos_mes[1], {'etiqueta': 'Febrero', 'cantidad': 0})
        self.assertEqual(datos_mes[2], {'etiqueta': 'Marzo', 'cantidad': 1})
        self.assertEqual(datos_mes[-1], {'etiqueta': 'Diciembre', 'cantidad': 0})

    def test_grafico_muestra_todos_los_meses_sin_registros(self):
        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@ejemplo.com',
            password='clave-segura',
        )
        self.client.force_login(usuario)

        response = self.client.get(reverse('ver_graficos_turistas'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="graficoMes"')
        self.assertEqual(len(response.context['datos_mes']), 12)
        self.assertTrue(
            all(dato['cantidad'] == 0 for dato in response.context['datos_mes'])
        )
