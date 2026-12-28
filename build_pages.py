"""Собрать публичную карту из архива репозитория без доступа к локальной базе."""
import os
from pathlib import Path
from shutil import copytree

import django
from django.core.management import call_command
from django.test import RequestFactory

from demo import settings


def main():
    os.environ["DJANGO_SETTINGS_MODULE"] = "demo.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    settings.FORCE_SCRIPT_NAME = "./"
    settings.STATIC_URL = "static/"
    django.setup()
    call_command("migrate", interactive=False, verbosity=0)

    from routes.models import Route
    from routes.views import route_map

    output = Path("_site")
    output.mkdir()
    copytree("routes/static", output / "static")
    downloads = output / "routes" / "gpx"
    downloads.mkdir(parents=True)
    for route in Route.objects.filter(published=True, filename__isnull=False):
        (downloads / route.filename).write_bytes(route.gpx)

    page = route_map(RequestFactory().get("/routes/"))
    (output / "index.html").write_bytes(page.content)


if __name__ == "__main__":
    main()
