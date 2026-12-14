import os
from pathlib import Path

from basis.settings.base import *  # noqa: F401,F403
from basis.settings.base import INSTALLED_APPS, REST_FRAMEWORK

BASE_DIR = Path(__file__).resolve().parents[2]
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "dev.sqlite3"}}
ROOT_URLCONF = "basis_example.urls"
REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}
