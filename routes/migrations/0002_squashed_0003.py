from django.db import migrations

from routes.archive import load_archive


class Migration(migrations.Migration):
    # В новых базах текущий архив уже содержит все исправления из 0003.
    replaces = [("routes", "0002_archive"), ("routes", "0003_organizer_tracks")]
    dependencies = [("routes", "0001_initial")]
    operations = [migrations.RunPython(load_archive)]
