import hashlib

from django.apps import apps
from django.db import transaction

from basis import policy
from basis.attachments.models import Attachment
from basis.attachments.sniff import verified_kind
from basis.audit.service import record, snapshot
from basis.conf import setting
from basis.errors import BasisError, NotFound

owners: dict[str, str] = {}


def allow(model, policy_prefix: str) -> None:
    owners[model._meta.label_lower] = policy_prefix


def owner_for(actor, target_type: str, target_id) -> tuple[object, str]:
    prefix = owners.get(target_type)
    if prefix is None:
        raise NotFound()
    model = apps.get_model(target_type)
    target = policy.scope(actor, f"{prefix}.read", model.objects.all()).filter(pk=target_id).first()
    if target is None:
        raise NotFound()
    return target, prefix


def attachments_of(target):
    return Attachment.objects.filter(target_type=target._meta.label_lower, target_id=str(target.pk))


def attach(actor, target, prefix: str, upload) -> Attachment:
    policy.check(actor, f"{prefix}.attach", target)
    if upload.size > setting("ATTACHMENT_MAX_BYTES", 10 * 1024 * 1024):
        raise BasisError("too_large", "파일이 너무 큽니다.", status=413)
    upload.seek(0)
    kind = verified_kind(upload.name, upload.read(16))
    upload.seek(0)
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    with transaction.atomic():
        attachment = Attachment.objects.create(
            target_type=target._meta.label_lower,
            target_id=str(target.pk),
            file=upload,
            original_name=upload.name,
            content_type=kind,
            size=upload.size,
            sha256=digest.hexdigest(),
            created_by=actor,
            updated_by=actor,
        )
        record(actor, f"{prefix}.attach", attachment, after=snapshot(attachment))
    return attachment


def detach(actor, target, prefix: str, attachment_id) -> Attachment:
    policy.check(actor, f"{prefix}.detach", target)
    with transaction.atomic():
        attachment = attachments_of(target).select_for_update().filter(pk=attachment_id).first()
        if attachment is None:
            raise NotFound()
        before = snapshot(attachment)
        attachment.soft_delete(by=actor)
        record(actor, f"{prefix}.detach", attachment, before=before, after=snapshot(attachment))
    return attachment


def mark_with_owner(sender, instance, by, **kwargs) -> None:
    if isinstance(instance, Attachment):
        return
    for attachment in attachments_of(instance):
        attachment.soft_delete(by=by)
