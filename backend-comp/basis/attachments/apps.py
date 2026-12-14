from django.apps import AppConfig


class AttachmentsConfig(AppConfig):
    name = "basis.attachments"
    label = "basis_attachments"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from basis.attachments.service import mark_with_owner
        from basis.models import soft_deleted

        soft_deleted.connect(mark_with_owner, dispatch_uid="basis_attachments_mark_with_owner")
