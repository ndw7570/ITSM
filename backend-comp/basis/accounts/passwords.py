from datetime import timedelta

from basis import clock
from basis.conf import setting


def is_stale(user) -> bool:
    changed = getattr(user, "password_changed_at", None)
    if changed is None:
        return False
    return clock.now() - changed > timedelta(days=setting("PASSWORD_MAX_AGE_DAYS", 90))
