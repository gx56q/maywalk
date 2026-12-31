"""Настройки сервера с HTTPS и постоянным каталогом для SQLite."""
import os
from pathlib import Path

from .settings import *

DEBUG = False
SECRET_KEY = os.environ["MAYWALK_SECRET_KEY"]
ALLOWED_HOSTS = [os.environ["MAYWALK_HOST"]]
DATA_DIR = Path(os.environ.get("MAYWALK_DATA_DIR", Path.home() / "maywalk-data"))
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DATA_DIR / "db.sqlite3",
}}
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# HSTS ограничен хостом карты. Политику поддоменов задаёт владелец домена.
SECURE_HSTS_SECONDS = 3600
