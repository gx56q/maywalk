from django.db import migrations

from routes.archive import load_archive


class Migration(migrations.Migration):
    dependencies = [("routes", "0001_initial")]
    operations = [migrations.RunPython(load_archive)]
