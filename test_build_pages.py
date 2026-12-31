from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase

from build_pages import export_site
from routes.models import Route


class PagesTests(TestCase):
    def test_rebuild_removes_unpublished_download(self):
        track = Route.objects.get(filename="2024-1.gpx")
        with TemporaryDirectory() as directory:
            site = Path(directory) / "_site"
            download = site / "routes" / "gpx" / track.filename
            export_site(site)
            self.assertEqual(download.read_bytes(), track.gpx)

            track.published = False
            track.save(update_fields=["published"])
            export_site(site)

            self.assertFalse(download.exists())
            self.assertNotIn(track.filename, (site / "index.html").read_text(encoding="utf-8"))
            self.assertTrue((site / "static/routes/map.js").is_file())
