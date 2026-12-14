from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "basis.accounts"
    label = "basis_accounts"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from basis.accounts import commands  # noqa: F401
