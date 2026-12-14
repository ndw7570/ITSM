from django.db import models

from basis.audit.models import AuditEntry
from basis.crypto import BlindIndexField, EncryptedField

HIDDEN = "***"
NEVER_SNAPSHOT = frozenset({"password"})


def snapshot(instance, fields=None) -> dict:
    result = {}
    for field in instance._meta.concrete_fields:
        if fields is not None and field.name not in fields:
            continue
        if isinstance(field, BlindIndexField) or field.name in NEVER_SNAPSHOT:
            continue
        if isinstance(field, EncryptedField):
            result[field.name] = HIDDEN if getattr(instance, field.attname) else None
            continue
        value = getattr(instance, field.attname)
        if isinstance(field, models.FileField):
            value = value.name if value else None
        result[field.name] = value
    return result


def record(actor, action: str, target=None, before=None, after=None, note: str = "") -> AuditEntry:
    authenticated = actor is not None and getattr(actor, "is_authenticated", False)
    return AuditEntry.objects.create(
        actor=actor if authenticated else None,
        actor_label=actor.get_username() if authenticated else "",
        action=action,
        target_type=target._meta.label_lower if target is not None else "",
        target_id=str(target.pk) if target is not None and target.pk is not None else "",
        before=before,
        after=after,
        note=note,
    )
