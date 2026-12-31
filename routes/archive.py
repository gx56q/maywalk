import csv
import json
import re
from pathlib import Path
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException

ARCHIVE = Path(__file__).parent / "archive"


def historical_routes():
    return json.loads((ARCHIVE / "history.json").read_text(encoding="utf-8"))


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


def catalog():
    routes = {}
    with (ARCHIVE / "routes.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            filename = row["file"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]+\.gpx", filename) or filename in routes:
                raise ValueError(f"Недопустимое или повторное имя файла {filename}")
            try:
                year = int(row["year"])
                km = float(row["km"])
                skip_tracks = int(row["skip_tracks"])
                if not (1900 <= year <= 9999 and 0 < km < 1000 and row["kind"] in {"walk", "bike"}):
                    raise ValueError("Проверьте год, дистанцию и тип маршрута")
                lines = segments((ARCHIVE / filename).read_bytes(), skip_tracks)
            except (ValueError, OSError) as error:
                raise ValueError(f"{filename} — {error}") from error
            routes[filename] = dict(file=filename, year=year, km=km, kind=row["kind"],
                                    name=row["name"], start=row["start"], lines=lines,
                                    skip_tracks=skip_tracks)
    return routes
