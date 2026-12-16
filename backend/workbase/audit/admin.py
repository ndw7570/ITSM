from django.contrib import admin

from workbase.audit.models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    list_display = ("occurred_at", "actor_name", "actor_role", "action", "target_type", "target_id")
    list_filter = ("actor_role", "target_type")
    search_fields = ("actor_name", "action", "detail")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
