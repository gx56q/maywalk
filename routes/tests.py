import json
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .archive import ARCHIVE, segments
from .models import Route


class GpxTests(SimpleTestCase):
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
    def test_ttrails_archive(self):
        routes = self.client.get(reverse("routes:map")).context["routes"]
        tracks = [r for r in routes if r["source"].startswith("https://ttrails.ru/routes/")]
        expected = {
            (2013, 20): 114, (2016, 17): 104, (2017, 18): 140, (2017, 27): 225,
            (2017, 50): 349, (2018, 18): 145, (2018, 35): 250,
            (2019, 18): 137, (2019, 36): 274,
        }
        self.assertCountEqual([(r["year"], r["km"]) for r in tracks], expected.keys())
        for r in tracks:
            self.assertEqual(r["kind"], "bike" if r["year"] == 2013 else "walk")
            self.assertEqual(len(r["lines"][0]), expected[r["year"], r["km"]])
            self.assertNotIn("url", r)

    def test_organizer_tracks_replaced_without_duplicates(self):
        tracks = Route.objects.filter(year=2024)
        self.assertEqual(tracks.count(), 5)
        for route in tracks:
            data = (ARCHIVE / route.filename).read_bytes()
            self.assertEqual(route.gpx, data)
            self.assertEqual(route.lines, segments(data))
        self.assertEqual([len(r.lines[0]) for r in tracks.order_by("filename")],
                         [156, 248, 183, 349, 473])

    def test_only_routes_with_tracks_are_listed(self):
        routes = self.client.get(reverse("routes:map")).context["routes"]
        for r in routes:
            with self.subTest(year=r["year"], name=r["name"]):
                self.assertTrue(r["lines"])
                self.assertTrue(all(len(line) >= 2 for line in r["lines"]))
                self.assertTrue(r.get("url") or r["source"].startswith("https://"))

    def test_historical_routes_keep_sources_separate_from_downloads(self):
        routes = self.client.get(reverse("routes:map")).context["routes"]
        tracks = [r for r in routes if r.get("url") and r["year"] in (2020, 2021)]
        self.assertEqual(len(tracks), 7)
        for route in tracks:
            response = self.client.get(route["url"])
            self.assertEqual(b"".join(response.streaming_content), (ARCHIVE / route["file"]).read_bytes())
        public_map = next(r for r in routes if r["year"] == 2019 and r["km"] == 50)
        self.assertTrue(public_map["lines"])
        self.assertIn("idilesom.com", public_map["source"])
        self.assertFalse(public_map.get("url"))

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

    def test_original_gpx(self):
        response = self.client.get(reverse("routes:download", args=["2023-3.gpx"]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        original = ARCHIVE / "2023-3.gpx"
        self.assertEqual(b"".join(response.streaming_content), original.read_bytes())

    def test_only_listed_tracks_download(self):
        for name in ["missing.gpx", "routes.csv", "tests.py"]:
            url = reverse("routes:download", args=[name])
            self.assertEqual(self.client.get(url).status_code, 404)


class AdminTests(TestCase):
    def setUp(self):
        self.url = reverse("admin:routes_route_add")
        self.staff = get_user_model().objects.create_superuser("editor")
        self.fields = dict(name="Веломаршрут", km="20", year="2013", kind="bike",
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
        route = Route.objects.get(kind="bike", filename__isnull=False, published=True)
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
            {"upload": SimpleUploadedFile("test.gpx", b"x" * (2 * 1024 * 1024 + 1))},
        ]
        for data in invalid:
            response = self.client.post(self.url, {**self.fields, **data})
            self.assertIn("upload", response.context["adminform"].form.errors)
        self.assertFalse(Route.objects.filter(kind="bike", filename__isnull=False).exists())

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

    def test_admin_lifecycle(self):
        self.client.force_login(self.staff)
        original = (ARCHIVE / "2023-1.gpx").read_bytes()
        upload = SimpleUploadedFile("bike.gpx", original)
        result = self.client.post(self.url, {**self.fields, "upload": upload})
        self.assertEqual(result.status_code, 302)
        route = Route.objects.get(kind="bike", filename__isnull=False)
        url = reverse("admin:routes_route_change", args=[route.pk])

        def public_bikes():
            routes = self.client.get(reverse("routes:map")).context["routes"]
            return [r for r in routes if r["kind"] == "bike" and r.get("url")]

        bike, = public_bikes()
        self.assertEqual(bike["lines"], segments(original))
        self.assertEqual(b"".join(self.client.get(bike["url"]).streaming_content), original)
        self.client.post(url, {**self.fields, "name": "Уралмаш"})
        self.assertEqual(public_bikes()[0]["name"], "Уралмаш")
        replacement = (ARCHIVE / "2024-2.gpx").read_bytes()
        new_file = SimpleUploadedFile("new.gpx", replacement)
        self.client.post(url, {**self.fields, "upload": new_file})
        self.assertEqual(self.client.get(bike["url"]).status_code, 404)
        bike, = public_bikes()
        self.assertEqual(bike["lines"], segments(replacement))
        self.fields.pop("published")
        self.client.post(url, self.fields)
        self.assertFalse(public_bikes())
        self.assertEqual(self.client.get(bike["url"]).status_code, 404)
        self.client.post(reverse("admin:routes_route_delete", args=[route.pk]), {"post": "yes"})
        self.assertFalse(Route.objects.filter(pk=route.pk).exists())
