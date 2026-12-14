from django.apps import AppConfig
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def check_required_settings() -> None:
    if "NUM_PROXIES" not in getattr(settings, "REST_FRAMEWORK", {}):
        raise ImproperlyConfigured("REST_FRAMEWORK['NUM_PROXIES'] 를 배포 구성(앞단 프록시 수)에 맞게 적어야 합니다.")


class BasisConfig(AppConfig):
    name = "basis"
    label = "basis"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        check_required_settings()
