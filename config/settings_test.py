"""Perfil explícito SOLO para pruebas portables sin motor SQL. No usar en defensa."""
import os
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-bikestore-0123456789-not-for-production")
from .settings import *
DATABASES = {"default": {"ENGINE":"django.db.backends.sqlite3", "NAME": os.getenv("BIKESTORE_TEST_DB") or BASE_DIR / "local_test.sqlite3"}}
ALLOWED_HOSTS += ["testserver"]
