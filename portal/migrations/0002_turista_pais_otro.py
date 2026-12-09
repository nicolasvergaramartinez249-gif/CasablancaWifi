from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='turista',
            name='pais_otro',
            field=models.CharField(
                blank=True,
                help_text='Completar solo si elegiste «Otro»',
                max_length=100,
                verbose_name='Otro país',
            ),
        ),
    ]
