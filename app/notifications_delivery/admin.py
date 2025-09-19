from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html

from .models import (
    NotificationChannel,
    ChannelConfig,
    UserNotificationChannel,
    DeliveryAttempt,
    DeliveryStrategy,
    DeliveryStep,
)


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

    list_editable = ["is_active"]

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

    ordering = ["channel", "is_active"]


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


@admin.register(DeliveryAttempt)
class DeliveryAttemptAdmin(admin.ModelAdmin):
    list_display = ["id", "message_user", "channel_type", "status_badge", "created_at"]

    list_filter = ["status", "user_channel__channel", "created_at"]

    search_fields = ["message__user__username", "message__user__email", "error_message"]

    ordering = ["-created_at"]
    list_per_page = 25

    # =============
    # DISPLAY METHODS
    # =============

    def message_user(self, obj):
        return obj.message.user.username

    message_user.short_description = "Пользователь"
    message_user.admin_order_field = "message__user__username"

    def channel_type(self, obj):
        return obj.user_channel.channel.name

    channel_type.short_description = "Канал"
    channel_type.admin_order_field = "user_channel__channel__type"

    def status_badge(self, obj):
        colors = {
            DeliveryAttempt.Status.PENDING: "#FFA500",  # оранжевый
            DeliveryAttempt.Status.SUCCESS: "#28A745",  # зелёный
            DeliveryAttempt.Status.FAILED: "#DC3545",  # красный
        }
        color = colors.get(obj.status, "#6C757D")
        return format_html(
            '<span style="padding: 4px 12px; border-radius: 20px; '
            "background-color: {}; color: white; font-weight: 500; "
            'font-size: 0.85em;">{}</span>',
            color,
            obj.get_status_display(),
        )

    status_badge.short_description = "Статус"


class DeliveryStepInline(admin.TabularInline):
    model = DeliveryStep
    extra = 1
    ordering = ["order"]


@admin.register(DeliveryStrategy)
class DeliveryStrategyAdmin(admin.ModelAdmin):
    list_display = ["name", "is_default", "created_at"]
    list_filter = ["is_default"]
    search_fields = ["name"]
    inlines = [DeliveryStepInline]
    readonly_fields = ["created_at", "updated_at"]


class DeliveryAttemptInline(admin.StackedInline):
    model = DeliveryAttempt
    extra = 0  # не показывать пустые формы для добавления
    can_delete = False  # запретить удаление
    show_change_link = True  # можно перейти на отдельную страницу объекта (опционально)

    # Поля, которые будут отображаться как readonly
    readonly_fields = [
        "user_channel",
        "status",
        "error_message",
        "sent_at",
        "external_id",
        "created_at",
        "updated_at",
    ]

    # Скрыть поля, которые не нужны для отображения вообще
    fields = readonly_fields  # ← только эти поля будут видны

    # Запретить добавление новых записей через инлайн
    def has_add_permission(self, request, obj=None):
        return False

    # Запретить редактирование
    def has_change_permission(self, request, obj=None):
        return False

    # Опционально: кастомный заголовок
    verbose_name = "Попытка доставки"
    verbose_name_plural = "Попытки доставки"
