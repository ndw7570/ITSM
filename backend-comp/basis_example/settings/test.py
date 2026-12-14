from basis.settings.base import *  # noqa: F401,F403
from basis.settings.base import INSTALLED_APPS, REST_FRAMEWORK, require_local_database

SECRET_KEY = "test-only-not-secret-padding-to-64-bytes-0123456789abcdef"
DEBUG = False
ALLOWED_HOSTS = ["testserver"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
require_local_database(DATABASES)
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
ROOT_URLCONF = "basis_example.urls"
INSTALLED_APPS = [*INSTALLED_APPS, "notes"]
BASIS = {
    "ROLES": ("writer", "reviewer"),
    "ENCRYPTION_KEYS": {"1": "dHR0dHR0dHR0dHR0dHR0dHR0dHR0dHR0dHR0dHR0dHQ="},
    "ENCRYPTION_KEY_VERSION": "1",
    "INDEX_KEY": "aWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWk=",
}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}
