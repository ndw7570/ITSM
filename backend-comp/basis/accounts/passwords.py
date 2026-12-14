import secrets
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from basis import clock
from basis.conf import setting
from basis.errors import Invalid


def is_stale(user) -> bool:
    changed = getattr(user, "password_changed_at", None)
    if changed is None:
        return False
    return clock.now() - changed > timedelta(days=setting("PASSWORD_MAX_AGE_DAYS", 90))


def temp_expired(user) -> bool:
    until = getattr(user, "temp_password_until", None)
    return until is not None and until < clock.now()


def make_temp_password() -> str:
    return secrets.token_urlsafe(12) + "-Tp9"


def set_password(user, raw: str, *, temporary: bool, field: str = "new") -> None:
    from basis.accounts.models import PasswordHistory

    try:
        validate_password(raw, user)
    except DjangoValidationError as error:
        raise Invalid("weak_password", "비밀번호 기준에 맞지 않습니다.", fields={field: error.messages}) from error
    now = clock.now()
    user.set_password(raw)
    user.password_changed_at = now
    user.temp_password_until = now + timedelta(days=setting("TEMP_PASSWORD_DAYS", 7)) if temporary else None
    user.token_generation += 1
    user.save(update_fields=["password", "password_changed_at", "temp_password_until", "token_generation"])
    if not temporary:
        PasswordHistory.objects.create(user=user, password_hash=user.password)
