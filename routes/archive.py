import csv
import json
import re
from pathlib import Path
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException

ARCHIVE = Path(__file__).parent / "archive"


def historical_routes():
    rows = json.loads((ARCHIVE / "history.json").read_text(encoding="utf-8"))
    # Миграции 0002 и 0003 выполняются до появления поля даты.
    for row in rows:
        row.pop("event_date", None)
    return rows


def point(node):
    lat = float(node.get("lat", "nan"))
    lon = float(node.get("lon", "nan"))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Недопустимые координаты")
    return [round(lat, 6), round(lon, 6)]


def read_lines(nodes, point_tag):
    lines = []
    for node in nodes:
        line = [point(p) for p in node.findall(point_tag)]
        if len(line) >= 2:
            lines.append(line)
    return lines


def segments(data, skip_tracks=0):
    try:
        root = fromstring(data, forbid_dtd=True)
    except (ParseError, DefusedXmlException, LookupError) as error:
        raise ValueError("Некорректный XML") from error
    if root.tag.split("}")[-1] != "gpx" or skip_tracks < 0:
        raise ValueError("Некорректный GPX или число пропускаемых треков")

    tracks = root.findall("{*}trk")[skip_tracks:]
    track_segments = (segment for track in tracks for segment in track.findall("{*}trkseg"))
    lines = read_lines(track_segments, "{*}trkpt")
    if not lines:
        lines = read_lines(root.findall("{*}rte"), "{*}rtept")
    if not lines:
        raise ValueError("Нет линий хотя бы с двумя точками")
    return lines


def map_segments(data, skip_tracks):
    lines = segments(data, skip_tracks)
    near_city = False
    for line in lines:
        for lat, lon in line:
            # Запас около 80 км за краем обзорной карты для длинных дистанций.
            if not (55.8 <= lat <= 57.84 and 58.65 <= lon <= 62.72):
                raise ValueError("Проверьте координаты трека. Есть точки далеко за пределами Екатеринбурга.")
            if 56.53 <= lat <= 57.1 and 60 <= lon <= 61.36:
                near_city = True
    if not near_city:
        raise ValueError("Маршрут должен проходить через Екатеринбург или его окрестности.")
    return lines


def read_gpx_route(row):
    filename = row["file"]
    year = int(row["year"])
    km = float(row["km"])
    skip_tracks = int(row["skip_tracks"])
    if not (1900 <= year <= 9999 and 0 < km < 1000 and row["kind"] in {"walk", "bike"}):
        raise ValueError("Проверьте год, дистанцию и тип маршрута")

    content = (ARCHIVE / filename).read_bytes()
    return dict(
        filename=filename, year=year, km=km, kind=row["kind"],
        name=row["name"], start=row["start"], skip_tracks=skip_tracks,
        gpx=content, lines=map_segments(content, skip_tracks),
    )


def gpx_routes():
    filenames = set()
    with (ARCHIVE / "routes.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            filename = row["file"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]+\.gpx", filename) or filename in filenames:
                raise ValueError(f"Недопустимое или повторное имя файла {filename}")
            filenames.add(filename)
            try:
                yield read_gpx_route(row)
            except (ValueError, OSError) as error:
                raise ValueError(f"{filename} — {error}") from error


def load_archive(apps, schema_editor):
    route = apps.get_model("routes", "Route")
    rows = [route(published=True, **data) for data in gpx_routes()]
    rows.extend(route(published=True, **data) for data in historical_routes())
    route.objects.using(schema_editor.connection.alias).bulk_create(rows)
