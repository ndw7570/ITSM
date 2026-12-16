from django.db import models

MODE_PARAM = "soft_delete_mode"
MODE_ALL = "all"
MODE_DELETED = "deleted"
MODES_INCLUDING_DELETED = (MODE_ALL, MODE_DELETED)


class SoftDeleteQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=False)

    def deleted(self):
        return self.filter(is_deleted=True)

    def delete(self):
        count = self.update(is_deleted=True)
        return count, {self.model._meta.label: count}

    delete.queryset_only = True

    def hard_delete(self):
        return super().delete()

    hard_delete.queryset_only = True


class SoftDeleteManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).alive()

    def all_with_deleted(self):
        return SoftDeleteQuerySet(self.model, using=self._db)

    def deleted_only(self):
        return self.all_with_deleted().deleted()

    def for_mode(self, mode):
        if mode == MODE_DELETED:
            return self.deleted_only()
        if mode == MODE_ALL:
            return self.all_with_deleted()
        return self.get_queryset()

    def reference_for_mode(self, mode):
        if mode in MODES_INCLUDING_DELETED:
            return self.all_with_deleted()
        return self.get_queryset()


class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False, db_comment="삭제여부")

    objects = SoftDeleteManager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.save(update_fields=["is_deleted"])
        return 1, {self._meta.label: 1}

    def hard_delete(self, using=None, keep_parents=False):
        return super().delete(using=using, keep_parents=keep_parents)
