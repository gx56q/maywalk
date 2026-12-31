from io import BytesIO

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_safe

from .models import Route


def render_map(request=None):
    routes = list(Route.objects.filter(published=True).values(
        "name", "year", "event_date", "km", "kind", "start", "lines", "source", "filename"
    ))
    for row in routes:
        row["km"] = float(row["km"])
        if row["event_date"]:
            row["event_date"] = row["event_date"].isoformat()
        else:
            del row["event_date"]
        filename = row.pop("filename")
        if filename:
            row["file"] = filename
            row["url"] = reverse("routes:download", args=[filename])
    return render_to_string("routes/map.html", {"routes": routes}, request=request)


@require_safe
def route_map(request):
    return HttpResponse(render_map(request))


@require_safe
def download(request, filename):
    route = get_object_or_404(Route.objects.only("gpx"), published=True, filename=filename)
    return FileResponse(BytesIO(route.gpx), as_attachment=True,
                        filename=filename, content_type="application/gpx+xml")
