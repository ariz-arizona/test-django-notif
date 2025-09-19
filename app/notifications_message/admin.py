from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html

from notifications_delivery.admin import DeliveryAttemptInline

from .models import MessageTemplate, Message


@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'name',
        'channel_type_display',
        'is_active',
        'created_at'
    ]

    list_filter = [
        'channel_type',
        'is_active',
        'created_at'
    ]

    search_fields = [
        'name',
        'subject_template',
        'body_template'
    ]

    list_editable = [
        'is_active'
    ]

    readonly_fields = [
        'created_at',
        'updated_at'
    ]

    fieldsets = (
        (_('Основное'), {
            'fields': ('name', 'channel_type', 'is_active')
        }),
        (_('Шаблоны'), {
            'fields': ('subject_template', 'body_template'),
            'description': _(
                '<strong>Для email:</strong> subject_template обязателен.<br>'
                '<strong>Для всех:</strong> body_template обязателен.<br>'
                'Используйте Django-шаблоны: <code>{{ code }}</code>, <code>{{ name }}</code> и т.д.'
            )
        }),
        (_('Системная информация'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    ordering = ['name', 'channel_type']

    def channel_type_display(self, obj):
        return obj.get_channel_type_display()
    channel_type_display.short_description = _('Тип канала')
    channel_type_display.admin_order_field = 'channel_type'

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = [
        'status_badge',
        'user_display',
        'created_at',
        'delivery_attempts_count'
    ]

    list_filter = [
        'status',
        'created_at'
    ]

    search_fields = [
        'user__username',
        'user__email'
    ]

    ordering = ['-created_at']
    inlines = [DeliveryAttemptInline]

    # =============
    # DISPLAY METHODS
    # =============

    def user_display(self, obj):
        return f"{obj.user.username}"
    user_display.short_description = 'Пользователь'
    user_display.admin_order_field = 'user__username'

    def status_badge(self, obj):
        colors = {
            Message.Status.PENDING: '#FFA500',    # оранжевый
            Message.Status.SENT: '#28A745',       # зелёный
            Message.Status.FAILED: '#DC3545',     # красный
            Message.Status.CANCELLED: '#6C757D',  # серый
        }
        color = colors.get(obj.status, '#6C757D')
        return format_html(
            '<span style="padding: 4px 12px; border-radius: 20px; '
            'background-color: {}; color: white; font-weight: 500; '
            'font-size: 0.85em;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Статус'

    def delivery_attempts_count(self, obj):
        count = obj.delivery_attempts.count()
        if count == 0:
            return "—"
        return count
    delivery_attempts_count.short_description = 'Попыток'
    delivery_attempts_count.admin_order_field = 'delivery_attempts__count'

    def get_queryset(self, request):
        # Оптимизация: подгружаем связанные попытки, чтобы не было N+1
        return super().get_queryset(request).prefetch_related('delivery_attempts')