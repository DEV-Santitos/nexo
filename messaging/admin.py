from django.contrib import admin

from .models import Conversation, Interview, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ["subject", "company", "student", "updated_at"]
    inlines = [MessageInline]


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ["conversation", "scheduled_at", "mode", "status"]
    list_filter = ["status", "mode"]
