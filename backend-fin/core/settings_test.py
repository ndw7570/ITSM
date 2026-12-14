import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-not-a-secret-0123456789abcdef0123456789")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("DJANGO_DEBUG", "True")
os.environ["AWS_S3_BUCKET"] = ""

from core.settings import *

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

SILENCED_SYSTEM_CHECKS = ["fields.W163"]

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
