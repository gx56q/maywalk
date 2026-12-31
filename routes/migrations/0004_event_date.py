import csv
import json
from datetime import date

from django.db import migrations, models

from routes.archive import ARCHIVE


def load_dates(apps, schema_editor):
    routes = apps.get_model("routes", "Route").objects.using(schema_editor.connection.alias)
    rows = json.loads((ARCHIVE / "history.json").read_text(encoding="utf-8"))
    with (ARCHIVE / "routes.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows.extend(csv.DictReader(stream))
    for row in rows:
        if not row.get("event_date"):
            continue
        day = date.fromisoformat(row["event_date"])
        if day.year != int(row["year"]):
            raise ValueError(f"{row['name']}: дата старта не совпадает с годом")
        key = {"filename": row["file"]} if row.get("file") else {"source": row["source"]}
        routes.filter(year=day.year, event_date=None, **key).update(event_date=day)


class Migration(migrations.Migration):
    dependencies = [("routes", "0002_squashed_0003")]
    operations = [
        migrations.AddField(
            model_name="route", name="event_date",
            field=models.DateField(blank=True, null=True, verbose_name="Дата старта"),
        ),
        migrations.RunPython(load_dates, migrations.RunPython.noop),
    ]
