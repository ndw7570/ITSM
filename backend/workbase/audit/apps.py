from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = "workbase.audit"
    label = "audit"
    verbose_name = "감사 기록"
    default_auto_field = "django.db.models.BigAutoField"
