from django.db import migrations

from routes.archive import ARCHIVE, historical_routes, segments


def refresh_archive(apps, schema_editor):
    routes = apps.get_model("routes", "Route").objects.using(schema_editor.connection.alias)
    # Новые базы уже получили актуальные файлы в 0002. При замене через
    # админку имя файла меняется, поэтому такие записи здесь не затрагиваем.
    for index in range(1, 6):
        filename = f"2024-{index}.gpx"
        data = (ARCHIVE / filename).read_bytes()
        routes.filter(year=2024, filename=filename, skip_tracks=0).exclude(gpx=data).update(
            gpx=data, lines=segments(data)
        )

    for row in historical_routes():
        if row["source"].startswith("https://ttrails.ru/routes/"):
            routes.get_or_create(source=row["source"], defaults={**row, "published": True})


class Migration(migrations.Migration):
    dependencies = [("routes", "0002_archive")]
    operations = [migrations.RunPython(refresh_archive)]
