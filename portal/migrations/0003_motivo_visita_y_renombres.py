from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0002_turista_pais_otro'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='turista',
            name='gustos',
        ),
        migrations.RenameField(
            model_name='turista',
            old_name='ip_address',
            new_name='direccion_ip',
        ),
        migrations.AddField(
            model_name='turista',
            name='motivo_visita',
            field=models.CharField(
                choices=[
                    ('historia', 'Historia'),
                    ('gastronomia', 'Gastronomía'),
                    ('trabajo', 'Trabajo'),
                    ('playas', 'Playas'),
                    ('paisajes', 'Paisajes'),
                    ('otro', 'Otro'),
                ],
                default='otro',
                max_length=20,
                verbose_name='Motivo de visita',
            ),
            preserve_default=False,
        ),
    ]
