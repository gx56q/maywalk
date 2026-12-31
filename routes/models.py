from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Route(models.Model):
    name = models.CharField("Название", max_length=150)
    year = models.PositiveSmallIntegerField("Год", validators=[MinValueValidator(1900), MaxValueValidator(9999)])
    event_date = models.DateField("Дата старта", null=True, blank=True)
    kind = models.CharField("Тип", max_length=4, choices=[("walk", "Пешком"), ("bike", "На велосипеде")],
                            default="walk")
    km = models.DecimalField("Дистанция, км", max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    start = models.CharField("Место старта", max_length=200)
    published = models.BooleanField("На карте", default=False)
    skip_tracks = models.PositiveSmallIntegerField("Пропустить служебных треков", default=0,
                                                  help_text="Обычно 0. Для GPX с линией меридиана в начале — 1.")
    filename = models.CharField("Имя файла", max_length=120, unique=True, null=True, editable=False)
    gpx = models.BinaryField(null=True)
    lines = models.JSONField(editable=False)
    source = models.URLField("Источник", blank=True, editable=False)

    class Meta:
        ordering = ["-year", "km", "pk"]
        verbose_name = "маршрут"
        verbose_name_plural = "Маршруты"

    def clean(self):
        if self.event_date and self.year and self.event_date.year != self.year:
            raise ValidationError({"event_date": "Дата старта должна относиться к выбранному году."})

    def __str__(self):
        return f"{self.name}, {self.year} год, {self.km:g} км"
