from django.contrib import admin

from .models import ConsultationRequest, ContactMessage, Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "city", "area_sqft", "category", "order")
    list_filter = ("category",)
    ordering = ("order",)


@admin.register(ConsultationRequest)
class ConsultationRequestAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "project_type", "location", "verified_via", "created_at")
    list_filter = ("project_type", "location", "verified_via")
    search_fields = ("name", "phone", "email")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "project_type", "location", "verified_via", "created_at")
    list_filter = ("project_type", "location", "verified_via")
    search_fields = ("name", "email", "phone", "message")
