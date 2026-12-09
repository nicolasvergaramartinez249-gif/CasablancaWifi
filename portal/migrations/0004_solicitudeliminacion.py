from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0003_motivo_visita_y_renombres'),
    ]

    operations = [
        migrations.CreateModel(
            name='SolicitudEliminacion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('correo', models.EmailField(max_length=254, verbose_name='Correo electrónico')),
                ('fecha_solicitud', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de solicitud')),
                ('direccion_ip', models.GenericIPAddressField(blank=True, null=True, verbose_name='IP')),
                ('procesada', models.BooleanField(default=False, verbose_name='Procesada')),
            ],
            options={
                'verbose_name': 'Solicitud de eliminación',
                'verbose_name_plural': 'Solicitudes de eliminación',
                'ordering': ['-fecha_solicitud'],
                'db_table': 'solicitud_eliminacion',
            },
        ),
    ]
