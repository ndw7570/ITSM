from django.apps import apps
from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied

from workbase import conf
from workbase.accounts import tier

INTEGER_TYPES = ("IntegerField", "BigIntegerField", "PositiveIntegerField", "PositiveBigIntegerField")


class AccountInUse(APIException):
    status_code = status.HTTP_409_CONFLICT


def decision_columns() -> dict[tuple[str, str], str]:
    found = {}
    for dotted, label in conf.setting("DECISION_COLUMNS").items():
        model_label, field = dotted.rsplit(".", 1)
        found[(model_label, field)] = label
    return found


def by_columns() -> list[tuple[type, str]]:
    return [
        (model, field.name)
        for model in apps.get_models()
        for field in model._meta.fields
        if field.name.endswith("_by") and field.get_internal_type() in INTEGER_TYPES
    ]


def rows_of(model):
    manager = model._default_manager
    return manager.all_with_deleted() if hasattr(manager, "all_with_deleted") else manager.all()


def decisions_of(user) -> dict[str, int]:
    decisions = decision_columns()
    held: dict[str, int] = {}
    for model, field in by_columns():
        label = decisions.get((model._meta.label, field))
        if label is None:
            continue
        count = rows_of(model).filter(**{field: user.pk}).count()
        if count:
            held[label] = held.get(label, 0) + count
    return held


def incidental_columns() -> list[tuple[type, str]]:
    decisions = decision_columns()
    return [(m, f) for m, f in by_columns() if (m._meta.label, f) not in decisions]


def guard_delete(actor, target) -> None:
    if actor.pk == target.pk:
        raise PermissionDenied("자기 계정은 지울 수 없습니다. 다른 관리자에게 요청해 주세요.")
    if tier.is_master(target):
        raise PermissionDenied("시스템 관리자 계정은 지울 수 없습니다.")
    if tier.outranks(target, actor):
        raise PermissionDenied("자기보다 높은 권한의 계정은 지울 수 없습니다.")


@transaction.atomic
def delete_account(actor, target) -> int:
    guard_delete(actor, target)
    held = decisions_of(target)
    if held:
        said = " · ".join(f"{label} {n}건" for label, n in held.items())
        raise AccountInUse(
            f"이 계정이 결정한 기록이 있어 지울 수 없습니다 - {said}. 대신 계정을 잠가 주세요.",
        )
    cleared = sum(
        rows_of(model).filter(**{field: target.pk}).update(**{field: None})
        for model, field in incidental_columns()
    )
    target.delete()
    return cleared
