"""Собрать публичную карту из архива репозитория без доступа к локальной базе."""
import os
from pathlib import Path
from shutil import copytree

import django
from django.core.management import call_command

from config import settings


def main():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    settings.FORCE_SCRIPT_NAME = "./"
    settings.STATIC_URL = "static/"
    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    export_site(Path("_site"))


def export_site(output):
    from routes.models import Route
    from routes.views import render_map

    copytree(Path(__file__).parent / "routes/static", output / "static", dirs_exist_ok=True)
    downloads = output / "routes" / "gpx"
    downloads.mkdir(parents=True, exist_ok=True)
    stale = set(downloads.glob("*.gpx"))
    tracks = Route.objects.filter(published=True, filename__isnull=False)
    for filename, data in tracks.values_list("filename", "gpx"):
        path = downloads / filename
        path.write_bytes(data)
        stale.discard(path)

    (output / "index.html").write_text(render_map(), encoding="utf-8", newline="\n")
    for path in stale:
        path.unlink()


if __name__ == "__main__":
    main()
