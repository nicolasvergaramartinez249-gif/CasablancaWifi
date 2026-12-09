from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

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
