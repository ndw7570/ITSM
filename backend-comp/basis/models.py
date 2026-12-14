from django.conf import settings
from django.db import models, transaction
from django.db.models import Q, UniqueConstraint
from django.dispatch import Signal

from basis import clock
from basis.conf import setting
from basis.errors import Conflict, Denied

soft_deleted = Signal()

PROTECTED_FIELDS = frozenset(
    {"id", "created_at", "updated_at", "created_by", "updated_by", "version", "deleted_at", "deleted_by"}
)


class BaseModel(models.Model):
    created_at = models.DateTimeField(default=clock.now, editable=False)
    updated_at = models.DateTimeField(default=clock.now, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    version = models.PositiveIntegerField(default=1, editable=False)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.updated_at = clock.now()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {*update_fields, "updated_at"}
        super().save(*args, **kwargs)


class SoftDeleteQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(deleted_at__isnull=True)

    def dead(self):
        return self.filter(deleted_at__isnull=False)

    def delete(self, by=None) -> int:
        with transaction.atomic():
            count = 0
            for row in self.alive().select_for_update():
                row.soft_delete(by=by)
                count += 1
            return count

    def hard_delete(self):
        if not setting("ALLOW_HARD_DELETE", False):
            raise Denied("hard_delete_disabled", "실제 삭제는 막혀 있습니다(BASIS['ALLOW_HARD_DELETE']).")
        return super().delete()


class AliveManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    def get_queryset(self):
        return super().get_queryset().alive()


class AllManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    pass


class SoftDeleteModel(BaseModel):
    deleted_at = models.DateTimeField(null=True, blank=True, editable=False)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )

    objects = AliveManager()
    all_objects = AllManager()

    soft_cascade: tuple[str, ...] = ()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        self.soft_delete(by=None)
        return 1, {self._meta.label: 1}

    def _children(self):
        for relation in self._meta.related_objects:
            if relation.one_to_many or relation.one_to_one:
                accessor = relation.get_accessor_name()
                model = relation.related_model
                manager = model.objects if hasattr(model, "objects") else model._default_manager
                yield accessor, manager.filter(**{relation.field.name: self})

    def soft_delete(self, by=None) -> None:
        if self.deleted_at is not None:
            return
        with transaction.atomic():
            for accessor, rows in self._children():
                if not rows.exists():
                    continue
                if accessor not in self.soft_cascade:
                    raise Conflict(
                        "has_children",
                        f"딸린 항목({accessor})이 남아 있어 지울 수 없습니다.",
                        fields={"relation": accessor},
                    )
                if not hasattr(rows, "alive"):
                    raise Conflict("cascade_not_soft", f"{accessor} 는 소프트 삭제 모델이 아닙니다.")
                for row in rows:
                    row.soft_delete(by=by)
            self.deleted_at = clock.now()
            self.deleted_by = by
            self.version += 1
            self.save(update_fields=["deleted_at", "deleted_by", "version"])
            soft_deleted.send(sender=type(self), instance=self, by=by)

    def restore(self, by=None) -> None:
        self.deleted_at = None
        self.deleted_by = None
        self.updated_by = by
        self.version += 1
        self.save(update_fields=["deleted_at", "deleted_by", "updated_by", "version"])


def alive_unique(*fields: str, name: str) -> UniqueConstraint:
    return UniqueConstraint(fields=list(fields), condition=Q(deleted_at__isnull=True), name=name)
