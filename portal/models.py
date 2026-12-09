from django.db import models


class Turista(models.Model):
    OPCIONES_GENERO = [
        ('M', 'Masculino'),
        ('F', 'Femenino'),
        ('O', 'Otro'),
        ('N', 'Prefiero no decir'),
    ]

    OPCIONES_PAIS_POR_CONTINENTE = [
        ('América', [
            ('AR', 'Argentina'),
            ('BR', 'Brasil'),
            ('CA', 'Canadá'),
            ('CL', 'Chile'),
            ('CO', 'Colombia'),
            ('MX', 'México'),
            ('PE', 'Perú'),
            ('US', 'Estados Unidos'),
            ('UY', 'Uruguay'),
        ]),
        ('Europa', [
            ('DE', 'Alemania'),
            ('ES', 'España'),
            ('FR', 'Francia'),
            ('IT', 'Italia'),
            ('PT', 'Portugal'),
            ('GB', 'Reino Unido'),
        ]),
        ('Asia', [
            ('CN', 'China'),
            ('KR', 'Corea del Sur'),
            ('IN', 'India'),
            ('JP', 'Japón'),
        ]),
        ('África', [
            ('EG', 'Egipto'),
            ('MA', 'Marruecos'),
            ('ZA', 'Sudáfrica'),
        ]),
        ('Oceanía', [
            ('AU', 'Australia'),
            ('NZ', 'Nueva Zelanda'),
        ]),
        ('Otros', [
            ('OT', 'Otro país no listado'),
        ]),
    ]
    OPCIONES_PAIS = [
        pais
        for _, paises in OPCIONES_PAIS_POR_CONTINENTE
        for pais in paises
    ]

    OPCIONES_REGION_CHILE = [
        ('AP', 'Arica y Parinacota'),
        ('TA', 'Tarapacá'),
        ('AN', 'Antofagasta'),
        ('AT', 'Atacama'),
        ('CO', 'Coquimbo'),
        ('VA', 'Valparaíso'),
        ('RM', 'Metropolitana de Santiago'),
        ('LI', "Libertador General Bernardo O'Higgins"),
        ('ML', 'Maule'),
        ('NB', 'Ñuble'),
        ('BI', 'Biobío'),
        ('AR', 'La Araucanía'),
        ('LR', 'Los Ríos'),
        ('LL', 'Los Lagos'),
        ('AI', 'Aysén del General Carlos Ibáñez del Campo'),
        ('MA', 'Magallanes y de la Antártica Chilena'),
    ]

    # Solo opciones fijas; "Otro" no abre campo de texto
    OPCIONES_MOTIVO_VISITA = [
        ('historia', 'Historia'),
        ('gastronomia', 'Gastronomía'),
        ('trabajo', 'Trabajo'),
        ('playas', 'Playas'),
        ('paisajes', 'Paisajes'),
        ('otro', 'Otro'),
    ]

    email = models.EmailField(verbose_name='Correo electrónico')
    genero = models.CharField(max_length=1, choices=OPCIONES_GENERO, verbose_name='Género')
    edad = models.PositiveIntegerField(verbose_name='Edad')
    pais = models.CharField(max_length=2, choices=OPCIONES_PAIS, verbose_name='País de origen')
    pais_otro = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Otro país',
        help_text='Completar solo si elegiste «Otro»',
    )
    region = models.CharField(
        max_length=2,
        choices=OPCIONES_REGION_CHILE,
        blank=True,
        default='',
        verbose_name='Región de Chile',
    )
    motivo_visita = models.CharField(
        max_length=20,
        choices=OPCIONES_MOTIVO_VISITA,
        verbose_name='Motivo de visita',
    )
    acepta_terminos = models.BooleanField(default=False, verbose_name='Acepto términos y condiciones')
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')
    direccion_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')

    class Meta:
        verbose_name = 'Turista'
        verbose_name_plural = 'Turistas'
        ordering = ['-fecha_registro']

    def __str__(self):
        return self.email


class SolicitudEliminacion(models.Model):
    correo = models.EmailField(verbose_name='Correo electrónico')
    fecha_solicitud = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de solicitud')
    direccion_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')
    procesada = models.BooleanField(default=False, verbose_name='Procesada')

    class Meta:
        db_table = 'solicitud_eliminacion'
        verbose_name = 'Solicitud de eliminación'
        verbose_name_plural = 'Solicitudes de eliminación'
        ordering = ['-fecha_solicitud']

    def __str__(self):
        return f'{self.correo} ({self.fecha_solicitud:%Y-%m-%d %H:%M})'
