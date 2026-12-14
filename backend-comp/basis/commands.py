from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, models, transaction
from rest_framework import serializers

from basis import policy
from basis.audit.service import record, snapshot
from basis.crypto import BlindIndexField, EncryptedField
from basis.errors import Conflict, Denied, Invalid, NotFound
from basis.models import PROTECTED_FIELDS
from basis.transitions import TransitionMixin


def _declared_fields(serializer_class) -> set[str]:
    return set(serializer_class().fields)


class Command:
    action: str = ""
    model: type[models.Model] | None = None
    input: type[serializers.Serializer] | None = None
    output: type[serializers.Serializer] | None = None
    audit_fields: tuple[str, ...] | None = None
    audit_note: str = ""
    creates: bool = False
    scope_action: str | None = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.__dict__.get("abstract", False):
            return
        if not cls.action:
            raise ImproperlyConfigured(f"{cls.__name__}: action 이 필요합니다.")
        if cls.input is not None:
            leaked = _declared_fields(cls.input) & (PROTECTED_FIELDS - {"version"})
            if leaked:
                raise ImproperlyConfigured(f"{cls.__name__}: 입력에 공용 칸 {sorted(leaked)} 를 둘 수 없습니다.")

    def run(self, actor, target, data):
        raise NotImplementedError


def _load_target(command_cls, actor, target_id):
    if command_cls.model is None:
        return None
    if target_id is None:
        raise Invalid("target_required", "대상이 필요합니다.")
    rows = command_cls.model.objects.all()
    if command_cls.scope_action:
        rows = policy.scope(actor, command_cls.scope_action, rows)
    target = rows.select_for_update().filter(pk=target_id).first()
    if target is None:
        raise NotFound()
    return target


def _validate(command_cls, payload) -> dict:
    if command_cls.input is None:
        return {}
    serializer = command_cls.input(data=payload or {})
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)


def _guard_account_target(actor, target) -> None:
    if target is not None and target._meta.label == settings.AUTH_USER_MODEL and not policy.can_manage(actor, target):
        raise Denied("cannot_manage", "자기보다 낮은 등급의 다른 계정만 다룰 수 있습니다.")


def execute(command_cls, actor, *, target_id=None, payload=None):
    rule = policy.require(actor, command_cls.action)
    try:
        return _execute(command_cls, rule, actor, target_id, payload)
    except IntegrityError as error:
        raise Conflict("duplicate", "이미 같은 값이 있습니다.") from error


def _execute(command_cls, rule, actor, target_id, payload):
    with transaction.atomic():
        target = _load_target(command_cls, actor, target_id)
        policy.check_object(actor, rule, target)
        _guard_account_target(actor, target)
        data = _validate(command_cls, payload)
        before = snapshot(target, command_cls.audit_fields) if target is not None else None
        command = command_cls()
        result = command.run(actor, target, data)
        audited = result if isinstance(result, models.Model) else target
        after = snapshot(audited, command_cls.audit_fields) if isinstance(audited, models.Model) else None
        record(actor, command_cls.action, audited, before=before, after=after, note=command.audit_note)
        return result


def _check_fields(model, fields) -> list[str]:
    if not fields or fields == "__all__" or isinstance(fields, str):
        raise ImproperlyConfigured(f"{model.__name__}: CRUD 칸 목록을 명시해야 합니다.")
    leaked = set(fields) & PROTECTED_FIELDS
    if leaked:
        raise ImproperlyConfigured(f"{model.__name__}: 공용 칸 {sorted(leaked)} 는 CRUD 로 열 수 없습니다.")
    if issubclass(model, TransitionMixin) and model.status_field in fields:
        raise ImproperlyConfigured(f"{model.__name__}: 상태 칸은 전이 명령으로만 바꿉니다.")
    return list(fields)


def _check_version(target, data) -> None:
    if data.pop("version") != target.version:
        raise Conflict("stale", "그사이 다른 사람이 고쳤습니다. 새로 불러와 주세요.")


def _readable_fields(model, fields) -> list[str]:
    hidden = {f.name for f in model._meta.concrete_fields if isinstance(f, (EncryptedField, BlindIndexField))}
    return [name for name in fields if name not in hidden]


def CrudCommands(model, fields, action_prefix: str, *, output=None, scope_action: str | None = None) -> dict[str, type[Command]]:
    fields = _check_fields(model, fields)

    create_input = type(
        f"{model.__name__}CreateInput",
        (serializers.ModelSerializer,),
        {"Meta": type("Meta", (), {"model": model, "fields": fields})},
    )
    update_input = type(
        f"{model.__name__}UpdateInput",
        (serializers.ModelSerializer,),
        {
            "version": serializers.IntegerField(),
            "Meta": type(
                "Meta",
                (),
                {"model": model, "fields": [*fields, "version"], "extra_kwargs": {f: {"required": False} for f in fields}},
            ),
        },
    )
    delete_input = type(f"{model.__name__}DeleteInput", (serializers.Serializer,), {"version": serializers.IntegerField()})
    output = output or type(
        f"{model.__name__}Output",
        (serializers.ModelSerializer,),
        {"Meta": type("Meta", (), {"model": model, "fields": ["id", "version", *_readable_fields(model, fields)]})},
    )

    def create_run(self, actor, target, data):
        return model.objects.create(**data, created_by=actor, updated_by=actor)

    def update_run(self, actor, target, data):
        _check_version(target, data)
        for name, value in data.items():
            setattr(target, name, value)
        target.updated_by = actor
        target.version += 1
        target.save()
        return target

    def delete_run(self, actor, target, data):
        _check_version(target, data)
        target.soft_delete(by=actor)
        return target

    def build(verb, run, target_model, input_class):
        attrs = {
            "action": f"{action_prefix}.{verb}",
            "model": target_model,
            "input": input_class,
            "output": output,
            "run": run,
            "creates": verb == "create",
            "scope_action": scope_action or f"{action_prefix}.read",
        }
        return type(f"{model.__name__}{verb.title()}", (Command,), attrs)

    return {
        "create": build("create", create_run, None, create_input),
        "update": build("update", update_run, model, update_input),
        "delete": build("delete", delete_run, model, delete_input),
    }
