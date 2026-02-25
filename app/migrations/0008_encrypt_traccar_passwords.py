from django.db import migrations


def encrypt_existing_passwords(apps, schema_editor):
    User = apps.get_model('app', 'User')
    for user in User.objects.all():
        if user.traccar_password:  
            user.save(update_fields=['traccar_password'])


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0007_remove_user_first_name_remove_user_last_name'),
    ]

    operations = [
        migrations.RunPython(
            encrypt_existing_passwords,
            reverse_code=migrations.RunPython.noop,
        ),
    ]