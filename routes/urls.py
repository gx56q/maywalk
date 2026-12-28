from django.urls import path

from . import views

app_name = "routes"
urlpatterns = [
    path("", views.route_map, name="map"),
    path("gpx/<str:filename>", views.download, name="download"),
]
