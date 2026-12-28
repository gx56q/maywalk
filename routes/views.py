from io import BytesIO

from django.http import FileResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .models import Route


@require_safe
def route_map(request):
    rows = Route.objects.filter(published=True).values(
        "name", "year", "km", "kind", "start", "lines", "source", "filename"
    )
    routes = []
    for row in rows:
        row["km"] = float(row["km"])
        filename = row.pop("filename")
        if filename:
            row["file"] = filename
            row["url"] = reverse("routes:download", args=[filename])
        routes.append(row)
    return render(request, "routes/map.html", {"routes": routes})


@require_safe
def download(request, filename):
    route = get_object_or_404(Route.objects.only("gpx"), published=True, filename=filename)
    return FileResponse(BytesIO(route.gpx), as_attachment=True,
                        filename=filename, content_type="application/gpx+xml")
