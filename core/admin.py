from django.contrib import admin

from .models import ActivityLog, SimulatedEmail


@admin.register(SimulatedEmail)
class SimulatedEmailAdmin(admin.ModelAdmin):
    list_display = ["to", "subject", "created_at"]
    search_fields = ["to", "subject"]


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "action", "detail", "ip"]
    list_filter = ["action"]
    search_fields = ["user__email", "detail"]

    def has_change_permission(self, request, obj=None):
        return False  # la bitácora no se edita
