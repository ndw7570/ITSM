from basis.errors import Conflict


class TransitionMixin:
    TRANSITIONS: dict[str, set[str]] = {}
    status_field = "status"

    def transition(self, to: str, *, by, expected_version: int) -> None:
        if expected_version != self.version:
            raise Conflict("stale", "그사이 다른 사람이 고쳤습니다. 새로 불러와 주세요.")
        current = getattr(self, self.status_field)
        if to not in self.TRANSITIONS.get(current, set()):
            raise Conflict("bad_transition", f"{current} 에서 {to} 로 갈 수 없습니다.")
        setattr(self, self.status_field, to)
        self.updated_by = by
        self.version += 1
        self.save(update_fields=[self.status_field, "updated_by", "version"])
