from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Майская прогулка"
admin.site.site_title = "Майская прогулка"
admin.site.index_title = "Управление архивом"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", RedirectView.as_view(pattern_name="routes:map")),
    path("routes/", include("routes.urls")),
]
