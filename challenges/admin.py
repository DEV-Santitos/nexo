from django.contrib import admin

from .models import Application, Challenge


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ["title", "company", "modality", "deadline", "status", "is_free"]
    list_filter = ["modality", "status"]
    search_fields = ["title", "description"]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["challenge", "student", "status", "created_at"]
    list_filter = ["status"]
