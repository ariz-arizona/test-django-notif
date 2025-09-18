# notifications_message/models.py

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from notifications_delivery.models import NotificationChannel  


class MessageTemplate(models.Model):
    """
    Шаблон сообщения для определённого типа канала.
    Может содержать переменные для рендеринга.
    """

    name = models.CharField(
        _('Название шаблона'),
        max_length=100,
        help_text=_('Например: "Подтверждение регистрации", "Сброс пароля"')
    )

    channel_type = models.CharField(
        _('Тип канала'),
        max_length=20,
        blank=True,
        choices=NotificationChannel.ChannelType.choices,
        help_text=_('Для какого канала предназначен шаблон.')
    )

    subject_template = models.CharField(
        _('Шаблон темы'),
        max_length=255,
        blank=True,
        help_text=_('Актуально для email. Поддерживает шаблонизацию, например: "Подтверждение {{ code }}"')
    )

    body_template = models.TextField(
        _('Шаблон тела сообщения'),
        help_text=_('Основной текст. Поддерживает шаблонизацию, например: "Ваш код: {{ code }}. Не сообщайте его никому."')
    )

    is_active = models.BooleanField(
        _('Активен'),
        default=True
    )

    created_at = models.DateTimeField(_('Создан'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Обновлён'), auto_now=True)

    class Meta:
        verbose_name = _('Шаблон сообщения')
        verbose_name_plural = _('Шаблоны сообщений')
        ordering = ['name', 'channel_type']

    def __str__(self):
        return f'{self.name} ({self.get_channel_type_display()})'
    
class Message(models.Model):
    """
    Конкретное сообщение для одного пользователя.
    Может быть создано на основе шаблона или вручную.
    Статус обновляется на основе DeliveryAttempt.
    """

    class Status(models.TextChoices):
        PENDING = 'pending', _('В ожидании')
        SENT = 'sent', _('Отправлено')
        FAILED = 'failed', _('Не удалось')
        CANCELLED = 'cancelled', _('Отменено')

    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        verbose_name=_('Пользователь'),
        related_name='messages'
    )

    template = models.ForeignKey(
        'MessageTemplate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Шаблон'),
        help_text=_('Если указан — subject и body генерируются из шаблона + context.')
    )

    delivery_strategy = models.ForeignKey(
        'notifications_delivery.DeliveryStrategy',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Стратегия доставки'),
        help_text=_('Определяет порядок и количество попыток для каналов. Если не указано — используется стратегия по умолчанию.')
    )


    subject = models.CharField(
        _('Тема'),
        max_length=255,
        blank=True,
        help_text=_('Заполняется автоматически из шаблона, если он указан.')
    )

    body = models.TextField(
        _('Тело сообщения'),
        help_text=_('Финальный текст для отправки. Генерируется из шаблона или задаётся вручную.')
    )

    context = models.JSONField(
        _('Контекст'),
        default=dict,
        blank=True,
        null=True,
        help_text=_('Данные для рендеринга шаблона, например: {"code": "123456", "name": "Алексей"}')
    )

    status = models.CharField(
        _('Статус'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True  # ← полезно для фильтрации
    )

    created_at = models.DateTimeField(_('Создано'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Обновлено'), auto_now=True)

    class Meta:
        verbose_name = _('Сообщение')
        verbose_name_plural = _('Сообщения')
        ordering = ['-created_at']

    def __str__(self):
        return f'Сообщение для {self.user} ({self.get_status_display()})'