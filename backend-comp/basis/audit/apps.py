from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = "basis.audit"
    label = "basis_audit"
    default_auto_field = "django.db.models.BigAutoField"
