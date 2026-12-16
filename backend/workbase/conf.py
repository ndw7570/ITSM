from django.conf import settings

MEGABYTE = 1024 * 1024

DEFAULTS = {
    "ROLES": (),
    "ACTOR_NAME_RESOLVER": None,
    "DECISION_COLUMNS": {},
    "DELETE_LABELS": {},
    "OPEN_WRITE_PREFIXES": ("/users/", "/admin"),
    "PASSWORD_CHANGE_OPEN_PREFIXES": ("/users/me/", "/users/password/", "/users/auth/"),
    "TEMP_PASSWORD_DAYS": 7,
    "TEMP_PASSWORD_LENGTH": 12,
    "UPLOAD_FOLDERS": {},
    "UPLOAD_RULES": {
        ".pdf": ("application/pdf", 20 * MEGABYTE),
        ".jpg": ("image/jpeg", 10 * MEGABYTE),
        ".jpeg": ("image/jpeg", 10 * MEGABYTE),
        ".png": ("image/png", 10 * MEGABYTE),
    },
}


def setting(name: str):
    configured = getattr(settings, "WORKBASE", {})
    if name in configured:
        return configured[name]
    return DEFAULTS[name]


def role_codes() -> tuple[str, ...]:
    return tuple(code for code, _ in setting("ROLES"))


def role_label(code: str) -> str:
    return dict(setting("ROLES")).get(code, code)
