from uuid import uuid4

from django import forms
from django.contrib import admin
from django.core.validators import FileExtensionValidator

from .archive import segments
from .models import Route


class RouteForm(forms.ModelForm):
    upload = forms.FileField(
        label="Трек GPX", required=False, validators=[FileExtensionValidator(["gpx"])],
        help_text="До 2 МБ. Чтобы оставить текущий трек, не выбирайте новый файл.",
    )

    class Meta:
        model = Route
        fields = ["name", "year", "kind", "km", "start", "upload", "skip_tracks", "published"]

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        upload = data.get("upload")
        route = self.instance
        if upload:
            if upload.size > 2 * 1024 * 1024:
                self.add_error("upload", "Размер файла превышает 2 МБ.")
                return data
            route.gpx = upload.read()
            route.filename = f"{uuid4().hex}.gpx"
            route.source = ""
        if route.gpx:
            try:
                route.lines = segments(route.gpx, data["skip_tracks"])
                if any(not (56.53 <= lat <= 57.1 and 60 <= lon <= 61.36)
                       for line in route.lines for lat, lon in line):
                    self.add_error("upload", "Трек выходит за границы карты Екатеринбурга.")
            except ValueError as error:
                self.add_error("upload", str(error))
        elif not route.lines:
            self.add_error("upload", "Загрузите GPX с координатами маршрута.")
        elif data["skip_tracks"]:
            self.add_error("skip_tracks", "Пропуск треков доступен только для GPX.")
        return data


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    form = RouteForm
    list_display = ["name", "year", "kind", "km", "start", "published"]
    list_filter = ["published", "kind", "year"]
    search_fields = ["name", "start"]
    list_editable = ["published"]
    readonly_fields = ["filename", "source"]
