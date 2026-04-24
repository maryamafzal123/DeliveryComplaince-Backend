from django.db import migrations


def encrypt_existing_passwords(apps, schema_editor):
    User = apps.get_model('app', 'User')
    for user in User.objects.exclude(traccar_password__isnull=True).exclude(traccar_password=''):
        user.save(update_fields=['traccar_password'])


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0006_alter_user_managers'),
    ]

    operations = [
        migrations.RunPython(
            encrypt_existing_passwords,
            reverse_code=migrations.RunPython.noop,
        ),
    ]