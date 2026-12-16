from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from workbase.accounts.models import UserProfile

User = get_user_model()


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0
    readonly_fields = ("tier", "credentials_version")


class UserWithProfileAdmin(UserAdmin):
    inlines = [UserProfileInline]
    list_display = ("username", "email", "role_label", "is_superuser", "is_active")

    @admin.display(description="역할")
    def role_label(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.role if profile and profile.role else "-"


if admin.site.is_registered(User):
    admin.site.unregister(User)
admin.site.register(User, UserWithProfileAdmin)
