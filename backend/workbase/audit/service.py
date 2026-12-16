from workbase import conf
from workbase.audit.models import AuditEntry

TITLE_SUFFIXES = ("_name", "_title", "_code")


def record(actor, action: str, detail: str = "", *, target=None, target_type: str = "",
           target_id="", default_role: str | None = None) -> AuditEntry:
    from workbase.accounts.roles import actor_name_of, actor_role_of

    if target is not None:
        target_type = target_type or target._meta.model_name
        target_id = target_id or target.pk
    return AuditEntry.objects.create(
        actor_id=getattr(actor, "pk", None),
        actor_name=actor_name_of(actor),
        actor_role=actor_role_of(actor, default=default_role),
        target_type=target_type,
        target_id="" if target_id in (None, "") else str(target_id),
        action=action,
        detail=detail or "",
    )


def title_of(instance) -> str:
    for field in instance._meta.fields:
        if field.name.endswith(TITLE_SUFFIXES) or field.name == "label":
            value = getattr(instance, field.name, None)
            if value:
                return str(value)
    return f"#{instance.pk}"


def record_delete(actor, instance, *, detail: str = "") -> AuditEntry:
    model = type(instance).__name__
    label = conf.setting("DELETE_LABELS").get(model, model)
    return record(actor, f"{label} 삭제", detail or title_of(instance), target=instance)
