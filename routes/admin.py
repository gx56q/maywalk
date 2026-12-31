from uuid import uuid4

from django import forms
from django.contrib import admin
from django.core.validators import FileExtensionValidator

from .archive import map_segments
from .models import Route


class RouteForm(forms.ModelForm):
    upload = forms.FileField(
        label="Трек GPX", required=False, validators=[FileExtensionValidator(["gpx"])],
        help_text="До 10 МБ. Чтобы оставить текущий трек, не выбирайте новый файл.",
    )

    class Meta:
        model = Route
        fields = ["name", "year", "event_date", "kind", "km", "start", "upload", "skip_tracks", "published"]

    def clean_upload(self):
        upload = self.cleaned_data["upload"]
        if upload and upload.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Размер файла превышает 10 МБ.")
        if not upload and self.instance.pk is None:
            raise forms.ValidationError("Загрузите GPX с координатами маршрута.")
        return upload.read() if upload else None

    def clean(self):
        data = super().clean()
        if self.errors or not {"upload", "skip_tracks"}.intersection(self.changed_data):
            return data

        upload = data["upload"]
        if not upload and not self.instance.filename:
            self.add_error("skip_tracks", "Пропуск треков доступен только для GPX.")
            return data

        try:
            data["lines"] = map_segments(upload or self.instance.gpx, data["skip_tracks"])
        except ValueError as error:
            self.add_error("upload" if upload else "skip_tracks", str(error))
        return data

    def save(self, commit=True):
        if "lines" in self.cleaned_data:
            self.instance.lines = self.cleaned_data["lines"]
        if upload := self.cleaned_data.get("upload"):
            self.instance.gpx = upload
            self.instance.filename = f"{uuid4().hex}.gpx"
            self.instance.source = ""
        return super().save(commit=commit)


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    form = RouteForm
    list_display = ["name", "year", "event_date", "kind", "km", "start", "published"]
    list_filter = ["published", "kind", "year"]
    search_fields = ["name", "start"]
    list_editable = ["published"]
    readonly_fields = ["filename", "source"]

    def get_queryset(self, request):
        return super().get_queryset(request).defer("gpx", "lines")
