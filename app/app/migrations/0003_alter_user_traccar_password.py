# app/migrations/0003_alter_user_traccar_password.py

from django.db import migrations
import app.models.user


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='user',
            name='traccar_password',
            field=app.models.user.EncryptedCharField(blank=True, null=True),
        ),
    ]