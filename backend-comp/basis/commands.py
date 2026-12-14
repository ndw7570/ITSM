from django.core.exceptions import ImproperlyConfigured
from django.db import models, transaction
from rest_framework import serializers

from basis import policy
from basis.audit.service import record, snapshot
from basis.errors import Conflict, Invalid, NotFound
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


def _load_target(command_cls, target_id):
    if command_cls.model is None:
        return None
    if target_id is None:
        raise Invalid("target_required", "대상이 필요합니다.")
    target = command_cls.model.objects.select_for_update().filter(pk=target_id).first()
    if target is None:
        raise NotFound()
    return target


def _validate(command_cls, payload) -> dict:
    if command_cls.input is None:
        return {}
    serializer = command_cls.input(data=payload or {})
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)


def execute(command_cls, actor, *, target_id=None, payload=None):
    with transaction.atomic():
        target = _load_target(command_cls, target_id)
        policy.check(actor, command_cls.action, target)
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


def CrudCommands(model, fields, action_prefix: str) -> dict[str, type[Command]]:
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
    output = type(
        f"{model.__name__}Output",
        (serializers.ModelSerializer,),
        {"Meta": type("Meta", (), {"model": model, "fields": ["id", "version", *fields]})},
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
        }
        return type(f"{model.__name__}{verb.title()}", (Command,), attrs)

    return {
        "create": build("create", create_run, None, create_input),
        "update": build("update", update_run, model, update_input),
        "delete": build("delete", delete_run, model, delete_input),
    }
