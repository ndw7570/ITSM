from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime, time

from django.utils import timezone

_frozen: ContextVar[datetime | None] = ContextVar("basis_frozen_now", default=None)


def now() -> datetime:
    frozen = _frozen.get()
    return frozen if frozen is not None else timezone.now()


def today() -> date:
    return timezone.localdate(now())


@contextmanager
def freeze(value: datetime | date):
    if not isinstance(value, datetime):
        value = timezone.make_aware(datetime.combine(value, time(12, 0)))
    elif timezone.is_naive(value):
        value = timezone.make_aware(value)
    token = _frozen.set(value)
    try:
        yield value
    finally:
        _frozen.reset(token)
