import csv
import json
import re
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .archive import ARCHIVE, map_segments, segments
from .models import Route


class GpxTests(SimpleTestCase):
    def test_long_route_can_cross_the_edge_of_the_city_map(self):
        data = b'<gpx><rte><rtept lat="56.8" lon="60.6"/><rtept lat="56.8" lon="59.95"/></rte></gpx>'
        self.assertEqual(map_segments(data, 0), [[[56.8, 60.6], [56.8, 59.95]]])
        with self.assertRaises(ValueError):
            map_segments(data.replace(b"59.95", b"0"), 0)

    def test_keeps_gaps_and_multiple_tracks(self):
        points = b'<trkpt lat="56.8" lon="60.6"/><trkpt lat="56.9" lon="60.7"/>'
        segment = b"<trkseg>" + points + b"</trkseg>"
        track = b"<trk>" + segment * 2 + b"</trk>"
        data = b'<gpx xmlns="urn:gpx">' + track * 2 + b"</gpx>"
        self.assertEqual(segments(data), [[[56.8, 60.6], [56.9, 60.7]]] * 4)

    def test_skips_map_grid_in_organizers_file(self):
        result = segments((ARCHIVE / "2023-2.gpx").read_bytes(), skip_tracks=1)
        self.assertEqual(len(result), 1)
        self.assertEqual(len(result[0]), 314)

    def test_invalid_files(self):
        for value in ["NaN", "91", "-580", "abc"]:
            with self.assertRaises(ValueError):
                segments(f'<gpx><rte><rtept lat="{value}" lon="60"/><rtept lat="56" lon="60"/></rte></gpx>'.encode())
        for data in [b"bad", b"<gpx/>", b'<!DOCTYPE gpx><gpx/>']:
            with self.assertRaises(ValueError):
                segments(data)

    def test_route_points(self):
        data = b'<gpx><rte><rtept lat="56" lon="60"/><rtept lat="57" lon="61"/></rte></gpx>'
        self.assertEqual(segments(data), [[[56, 60], [57, 61]]])

    def test_empty_track_does_not_hide_route_points(self):
        data = (b'<gpx><trk><trkseg/></trk>'
                b'<rte><rtept lat="56" lon="60"/><rtept lat="57" lon="61"/></rte></gpx>')
        self.assertEqual(segments(data), [[[56, 60], [57, 61]]])


class MapTests(TestCase):
    def test_two_starts_in_one_year_keep_their_dates(self):
        for day in (12, 19):
            Route.objects.create(
                name="Тест", year=2028, event_date=date(2028, 5, day), km=80, start="УрФУ",
                lines=[[[56.8, 60.6], [56.9, 60.7]]], source="https://example.org/route", published=True,
            )
        routes = self.client.get(reverse("routes:map")).context["routes"]
        self.assertCountEqual([r["event_date"] for r in routes if r["name"] == "Тест"],
                              ["2028-05-12", "2028-05-19"])

    def test_date_must_belong_to_the_season(self):
        route = Route(year=2028, event_date=date(2027, 5, 1))
        with self.assertRaises(ValidationError) as error:
            route.clean()
        self.assertIn("event_date", error.exception.message_dict)

    def test_public_sources_match_history(self):
        history = json.loads((ARCHIVE / "history.json").read_text(encoding="utf-8"))
        routes = self.client.get(reverse("routes:map")).context["routes"]
        sources = [r for r in routes if r["source"]]
        self.assertCountEqual(sources, history)
        self.assertEqual(len(routes), len(sources) + sum("url" in r for r in routes))

    def test_catalog_matches_downloads_and_geometry(self):
        with (ARCHIVE / "routes.csv").open(encoding="utf-8-sig", newline="") as stream:
            catalog = list(csv.DictReader(stream))
        routes = self.client.get(reverse("routes:map")).context["routes"]
        downloads = {r["file"]: r for r in routes if "url" in r}
        self.assertCountEqual(downloads, [row["file"] for row in catalog])
        for row in catalog:
            with self.subTest(filename=row["file"]):
                route = downloads[row["file"]]
                self.assertEqual(route["kind"], row["kind"])
                self.assertEqual(route["year"], int(row["year"]))
                self.assertEqual(route.get("event_date") or "", row.get("event_date") or "")
                self.assertEqual(route["km"], float(row["km"]))
                self.assertEqual(route["name"], row["name"])
                self.assertEqual(route["start"], row["start"])
                self.assertFalse(route["source"])
                original = (ARCHIVE / row["file"]).read_bytes()
                response = self.client.get(route["url"])
                self.assertIn("attachment", response["Content-Disposition"])
                self.assertEqual(b"".join(response.streaming_content), original)
                self.assertEqual(route["lines"], segments(original, int(row["skip_tracks"])))

    def test_only_routes_with_tracks_are_listed(self):
        routes = self.client.get(reverse("routes:map")).context["routes"]
        for r in routes:
            with self.subTest(year=r["year"], name=r["name"]):
                self.assertTrue(r["lines"])
                self.assertTrue(all(len(line) >= 2 for line in r["lines"]))
                self.assertTrue(r.get("url") or r["source"].startswith("https://"))

    def test_map_uses_real_archive(self):
        page = self.client.get(reverse("routes:map"))
        self.assertEqual(page.status_code, 200)
        ids = re.findall(r' id="([^"]+)"', page.content.decode())
        self.assertEqual(len(ids), len(set(ids)), "Повторяются id элементов страницы")
        payload = page.content.decode().split('<script id="data" type="application/json">')[1].split("</script>")[0]
        routes = json.loads(payload)
        self.assertIn("Шарташская кругосветка", {r["name"] for r in routes})
        self.assertIn("Сквер Канделя", {r["start"] for r in routes})
        for route in routes:
            for line in route["lines"]:
                self.assertTrue(all(56 < lat < 58 and 59 < lon < 62 for lat, lon in line))

    def test_only_listed_tracks_download(self):
        for name in ["missing.gpx", "routes.csv", "tests.py"]:
            url = reverse("routes:download", args=[name])
            self.assertEqual(self.client.get(url).status_code, 404)


class AdminTests(TestCase):
    def setUp(self):
        self.url = reverse("admin:routes_route_add")
        self.staff = get_user_model().objects.create_superuser("editor")
        self.fields = dict(name="Тестовый веломаршрут", km="20", year="2027", kind="bike",
                           start="Старт", skip_tracks="0", published="on")

    def test_staff_required(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(get_user_model().objects.create_user("guest"))
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_editor_can_publish_without_access_to_users_or_deletion(self):
        editor = get_user_model().objects.create_user("organizer", is_staff=True)
        editor.user_permissions.set(Permission.objects.filter(
            content_type__app_label="routes", codename__in=["view_route", "add_route", "change_route"]
        ))
        self.client.force_login(editor)
        upload = SimpleUploadedFile("route.gpx", (ARCHIVE / "2024-1.gpx").read_bytes())
        response = self.client.post(self.url, {**self.fields, "upload": upload})
        self.assertEqual(response.status_code, 302)
        route = Route.objects.get(name=self.fields["name"], published=True)
        download = self.client.get(reverse("routes:download", args=[route.filename]))
        self.assertEqual(b"".join(download.streaming_content), (ARCHIVE / "2024-1.gpx").read_bytes())
        self.assertEqual(self.client.get(reverse("admin:auth_user_changelist")).status_code, 403)
        delete = reverse("admin:routes_route_delete", args=[route.pk])
        self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)

    def test_editing_metadata_keeps_the_original_file_and_geometry(self):
        self.client.force_login(self.staff)
        route = Route.objects.get(filename="2023-2.gpx")
        url = reverse("admin:routes_route_change", args=[route.pk])
        form = self.client.get(url).context["adminform"].form
        self.assertTrue({"gpx", "lines"} <= form.instance.get_deferred_fields())
        response = self.client.post(url, {**form.initial, "name": "Новое название"})
        self.assertEqual(response.status_code, 302)
        updated = Route.objects.get(pk=route.pk)
        self.assertEqual(updated.name, "Новое название")
        routes = self.client.get(reverse("routes:map")).context["routes"]
        self.assertIn(updated.name, [r["name"] for r in routes])
        self.assertEqual(updated.gpx, route.gpx)
        self.assertEqual(updated.lines, route.lines)
        self.assertEqual(updated.filename, route.filename)

    def test_rejects_missing_or_invalid_gpx(self):
        self.client.force_login(self.staff)
        invalid = [
            {},
            {"upload": SimpleUploadedFile("test.gpx", b"<gpx/>")},
            {"upload": SimpleUploadedFile("bad.gpx", b'<?xml version="1.0" encoding="madeup"?><gpx/>')},
            {"upload": SimpleUploadedFile("test.gpx", b'<gpx><rte><rtept lat="0" lon="0"/><rtept lat="1" lon="1"/></rte></gpx>')},
            {"upload": SimpleUploadedFile("test.gpx", b"x" * (10 * 1024 * 1024 + 1))},
        ]
        for data in invalid:
            response = self.client.post(self.url, {**self.fields, **data})
            self.assertIn("upload", response.context["adminform"].form.errors)
        self.assertFalse(Route.objects.filter(name=self.fields["name"]).exists())

    def test_large_gpx_keeps_all_bytes(self):
        self.client.force_login(self.staff)
        original = (ARCHIVE / "2024-1.gpx").read_bytes() + b" " * (2 * 1024 * 1024)
        upload = SimpleUploadedFile("long.gpx", original)
        response = self.client.post(self.url, {**self.fields, "upload": upload, "event_date": "2027-05-16"})
        self.assertEqual(response.status_code, 302)
        route = Route.objects.get(name=self.fields["name"])
        self.assertEqual(route.event_date, date(2027, 5, 16))
        self.assertEqual(route.gpx, original)

    def test_changing_skip_tracks_rebuilds_lines_and_rejects_empty_result(self):
        self.client.force_login(self.staff)
        route = Route.objects.get(filename="2023-2.gpx")
        url = reverse("admin:routes_route_change", args=[route.pk])
        initial = self.client.get(url).context["adminform"].form.initial
        response = self.client.post(url, {**initial, "skip_tracks": 0})
        self.assertEqual(response.status_code, 302)
        route.refresh_from_db()
        self.assertEqual(route.lines, segments(route.gpx))

        invalid = self.client.post(url, {**initial, "skip_tracks": 100})
        self.assertIn("skip_tracks", invalid.context["adminform"].form.errors)
        route.refresh_from_db()
        self.assertEqual(route.skip_tracks, 0)
        self.assertEqual(route.lines, segments(route.gpx))

    def test_list_editor_hides_route_and_keeps_track(self):
        self.client.force_login(self.staff)
        url = reverse("admin:routes_route_changelist")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        forms = response.context["cl"].formset
        post = {"form-TOTAL_FORMS": len(forms), "form-INITIAL_FORMS": len(forms)}
        for i, form in enumerate(forms):
            post[f"form-{i}-id"] = form.instance.pk
            if i:
                post[f"form-{i}-published"] = "on"
        original = forms[0].instance
        self.assertTrue({"gpx", "lines"} <= original.get_deferred_fields())
        self.assertEqual(self.client.post(url, {**post, "_save": "1"}).status_code, 302)
        hidden = Route.objects.get(pk=original.pk)
        self.assertFalse(hidden.published)
        self.assertEqual(original.lines, hidden.lines)
        self.assertEqual(Route.objects.filter(published=False).count(), 1)

    def test_empty_archive(self):
        Route.objects.update(published=False)
        self.assertEqual(self.client.get(reverse("routes:map")).context["routes"], [])

    def test_attaching_gpx_replaces_source_in_place(self):
        self.client.force_login(self.staff)
        route = Route.objects.create(
            name="Маршрут по ссылке", year=2013, kind="bike", km=20, start="Старт",
            source="https://example.org/track", lines=[[[56.8, 60.6], [56.9, 60.7]]], published=True,
        )
        url = reverse("admin:routes_route_change", args=[route.pk])
        original = (ARCHIVE / "2024-1.gpx").read_bytes()
        initial = self.client.get(url).context["adminform"].form.initial
        upload = SimpleUploadedFile("original.gpx", original)
        response = self.client.post(url, {**initial, "event_date": "", "upload": upload})
        self.assertEqual(response.status_code, 302)
        route.refresh_from_db()
        self.assertEqual(route.source, "")
        self.assertEqual(route.gpx, original)
        routes = self.client.get(reverse("routes:map")).context["routes"]
        published, = [r for r in routes if r["name"] == route.name]
        self.assertEqual(published["file"], route.filename)
        self.assertEqual(published["lines"], segments(original))

    def test_invalid_replacement_preserves_download(self):
        self.client.force_login(self.staff)
        route = Route.objects.get(filename="2024-1.gpx")
        url = reverse("admin:routes_route_change", args=[route.pk])
        invalid = SimpleUploadedFile("bad.gpx", b"<gpx/>")
        response = self.client.post(url, {**self.fields, "upload": invalid})

        self.assertIn("upload", response.context["adminform"].form.errors)
        download = self.client.get(reverse("routes:download", args=[route.filename]))
        self.assertEqual(b"".join(download.streaming_content), route.gpx)
        self.assertEqual(Route.objects.get(pk=route.pk).lines, route.lines)

    def test_replacing_file_retires_old_download(self):
        self.client.force_login(self.staff)
        route = Route.objects.get(filename="2024-1.gpx")
        url = reverse("admin:routes_route_change", args=[route.pk])
        old_download = reverse("routes:download", args=[route.filename])
        replacement = (ARCHIVE / "2024-2.gpx").read_bytes()
        upload = SimpleUploadedFile("new.gpx", replacement)
        response = self.client.post(url, {**self.fields, "upload": upload})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(old_download).status_code, 404)
        route.refresh_from_db()
        routes = self.client.get(reverse("routes:map")).context["routes"]
        updated, = [r for r in routes if r.get("file") == route.filename]
        self.assertEqual(updated["lines"], segments(replacement))
        self.assertEqual(b"".join(self.client.get(updated["url"]).streaming_content), replacement)

    def test_hiding_blocks_download_before_deletion(self):
        self.client.force_login(self.staff)
        route = Route.objects.get(filename="2024-1.gpx")
        url = reverse("admin:routes_route_change", args=[route.pk])
        initial = self.client.get(url).context["adminform"].form.initial
        initial.pop("published")
        self.assertEqual(self.client.post(url, initial).status_code, 302)

        routes = self.client.get(reverse("routes:map")).context["routes"]
        self.assertNotIn(route.filename, [r.get("file") for r in routes])
        download = reverse("routes:download", args=[route.filename])
        self.assertEqual(self.client.get(download).status_code, 404)
        self.client.post(reverse("admin:routes_route_delete", args=[route.pk]), {"post": "yes"})
        self.assertFalse(Route.objects.filter(pk=route.pk).exists())
