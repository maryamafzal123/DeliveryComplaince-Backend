from django.db import migrations

def create_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')  
    roles = ['admin', 'fleet', 'pepsi']
    for role in roles:
        Group.objects.get_or_create(name=role)

def remove_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')  
    roles = ['admin', 'fleet', 'pepsi']
    Group.objects.filter(name__in=roles).delete()

class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),  
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_roles, remove_roles),
    ]