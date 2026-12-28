from django.db import migrations

from routes.archive import ARCHIVE, catalog, historical_routes


def load_archive(apps, schema_editor):
    route = apps.get_model("routes", "Route")
    rows = []
    for filename, data in catalog().items():
        data.pop("file")
        rows.append(route(filename=filename, gpx=(ARCHIVE / filename).read_bytes(), published=True, **data))
    rows.extend(route(published=True, **data) for data in historical_routes())
    route.objects.using(schema_editor.connection.alias).bulk_create(rows)


class Migration(migrations.Migration):
    dependencies = [("routes", "0001_initial")]
    operations = [migrations.RunPython(load_archive)]
