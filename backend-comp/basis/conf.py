from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

_MISSING = object()


def setting(name: str, default=_MISSING):
    values = getattr(settings, "BASIS", {})
    if name in values:
        return values[name]
    if default is not _MISSING:
        return default
    raise ImproperlyConfigured(f"settings.BASIS['{name}'] 이 필요합니다.")
