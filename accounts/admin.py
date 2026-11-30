from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Career, CompanyProfile, EmailCode, Institution, StudentProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["email"]
    list_display = ["email", "role", "email_verified", "is_active", "is_staff", "date_joined"]
    list_filter = ["role", "email_verified", "is_active", "is_staff"]
    search_fields = ["email", "first_name", "last_name"]
    fieldsets = (
        (None, {"fields": ("email", "password", "role", "email_verified")}),
        ("Datos personales", {"fields": ("first_name", "last_name")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "role", "password1", "password2")}),)


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ["name", "short_name", "domain", "active"]
    list_editable = ["active"]
    search_fields = ["name", "domain"]


admin.site.register(Career)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["full_name", "user", "institution", "career", "term", "verified_at", "graduated"]
    list_filter = ["institution", "career", "graduated"]
    search_fields = ["full_name", "user__email"]


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "kind", "rfc", "verification_status"]
    list_filter = ["verification_status", "kind"]
    search_fields = ["name", "user__email", "rfc"]
    actions = ["approve"]

    @admin.action(description="Marcar como Empresa Verificada")
    def approve(self, request, queryset):
        from django.utils import timezone
        queryset.update(verification_status="verified", verified_at=timezone.now())


@admin.register(EmailCode)
class EmailCodeAdmin(admin.ModelAdmin):
    list_display = ["email", "purpose", "created_at", "used", "attempts"]
    list_filter = ["purpose", "used"]
