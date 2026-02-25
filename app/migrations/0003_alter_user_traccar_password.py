import django_cryptography.fields
from django.db import migrations
import django.db.models.fields


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='user',
            name='traccar_password',
            field=django_cryptography.fields.encrypt(
                django.db.models.fields.CharField(blank=True, max_length=255, null=True)
            ),
        ),
    ]