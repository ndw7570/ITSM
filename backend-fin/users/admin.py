from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from users.models import UserProfile
from users.roles import role_label


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    # 프로필을 따로 만들게 하면 역할 없는 계정이 생긴다. 계정 화면에서 같이 넣는다
    extra = 0


class UserWithProfileAdmin(UserAdmin):
    inlines = [UserProfileInline]
    list_display = ("username", "email", "_role", "is_superuser", "is_active")

    @admin.display(description="역할")
    def _role(self, obj):
        profile = getattr(obj, "profile", None)
        return role_label(profile.role) if profile and profile.role else "—"


admin.site.unregister(User)
admin.site.register(User, UserWithProfileAdmin)
