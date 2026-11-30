from django.contrib import admin

from .models import Category, Comment, Project, ProjectImage, ProjectMember, ProjectStage, ProjectView, SavedProject


class ImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 0


class StageInline(admin.TabularInline):
    model = ProjectStage
    extra = 0


class MemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "category", "status", "is_published", "created_at"]
    list_filter = ["status", "category", "is_published"]
    search_fields = ["title", "summary", "technologies", "owner__email"]
    inlines = [MemberInline, StageInline, ImageInline]


admin.site.register(Category)
admin.site.register(Comment)
admin.site.register(SavedProject)
admin.site.register(ProjectView)
