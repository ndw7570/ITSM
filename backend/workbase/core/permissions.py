from rest_framework.permissions import BasePermission

from workbase import conf

ANY_ROLE = "__any_role__"
NO_ONE: tuple[str, ...] = ()


def resolve(allowed) -> tuple[str, ...]:
    if allowed == ANY_ROLE:
        return conf.role_codes()
    return tuple(allowed)


class HasRole(BasePermission):
    message = "이 동작을 할 권한이 없습니다."

    def has_permission(self, request, view) -> bool:
        from workbase.accounts.roles import has_role

        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return False
        table = getattr(view, "allowed_roles", None)
        if not table:
            return False
        return has_role(user, self.allowed_for(table, view, request))

    @staticmethod
    def allowed_for(table: dict, view, request) -> tuple[str, ...]:
        key = getattr(view, "action", None) or request.method.lower()
        if key in table:
            return resolve(table[key])
        return resolve(table.get("*", NO_ONE))
