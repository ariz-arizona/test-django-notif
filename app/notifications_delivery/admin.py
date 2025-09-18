from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import NotificationChannel, ChannelConfig, UserNotificationChannel


# Register your models here.
@admin.register(NotificationChannel)
class NotificationChannelAdmin(admin.ModelAdmin):
    list_display = ["type", "name", "is_active", "created_at"]

    list_filter = ["is_active", "created_at"]

    search_fields = ["name", "type"]

    readonly_fields = ["created_at", "updated_at"]
    fieldsets = (
        (_("Основное"), {"fields": ("type", "name", "is_active")}),
        (
            _("Системная информация"),
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),  # свёрнуто по умолчанию
            },
        ),
    )


@admin.register(ChannelConfig)
class ChannelConfigAdmin(admin.ModelAdmin):
    list_display = ["name", "channel", "is_active", "created_at"]

    list_filter = ["channel", "is_active", "created_at"]

    search_fields = [
        "name",
    ]

    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        (_("Основное"), {"fields": ("channel", "name", "is_active")}),
        (
            _("Конфигурация"),
            {
                "fields": ("config",),
                "description": 'JSON-объект с настройками провайдера. Пример: {"api_key": "...", "sender": "..."}',
            },
        ),
        (
            _("Системная информация"),
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    ordering = ["channel", "name"]


@admin.register(UserNotificationChannel)
class UserNotificationChannelAdmin(admin.ModelAdmin):
    list_display = ["user", "channel", "recipient", "is_active", "created_at"]

    list_filter = ["channel", "is_active", "created_at"]

    search_fields = ["user__username", "user__email", "recipient"]

    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        (_("Основное"), {"fields": ("user", "channel", "recipient", "is_active")}),
        (
            _("Системная информация"),
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    ordering = ["user", "channel"]
