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

    def clean_upload(self):
        upload = self.cleaned_data["upload"]
        if upload and upload.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Размер файла превышает 2 МБ.")
        if not upload and self.instance.pk is None:
            raise forms.ValidationError("Загрузите GPX с координатами маршрута.")
        return upload

    def clean(self):
        data = super().clean()
        if self.errors or not {"upload", "skip_tracks"}.intersection(self.changed_data):
            return data

        route = self.instance
        upload = data["upload"]
        if not upload and not route.filename:
            self.add_error("skip_tracks", "Пропуск треков доступен только для GPX.")
            return data

        content = upload.read() if upload else route.gpx
        try:
            lines = segments(content, data["skip_tracks"])
        except ValueError as error:
            self.add_error("upload" if upload else "skip_tracks", str(error))
            return data

        if any(not (56.53 <= lat <= 57.1 and 60 <= lon <= 61.36)
               for line in lines for lat, lon in line):
            self.add_error("upload", "Трек выходит за границы карты Екатеринбурга.")
            return data
        route.lines = lines
        if upload:
            route.gpx = content
            route.filename = f"{uuid4().hex}.gpx"
            route.source = ""
        return data


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    form = RouteForm
    list_display = ["name", "year", "kind", "km", "start", "published"]
    list_filter = ["published", "kind", "year"]
    search_fields = ["name", "start"]
    list_editable = ["published"]
    readonly_fields = ["filename", "source"]

    def get_queryset(self, request):
        return super().get_queryset(request).defer("gpx", "lines")
