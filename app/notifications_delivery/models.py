from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _


class NotificationChannel(models.Model):
    """
    Типы каналов уведомлений: email, sms, telegram и т.д.
    Это справочник — меняется редко.
    """

    class ChannelType(models.TextChoices):
        EMAIL = "email", _("Email")
        SMS = "sms", _("SMS")
        TELEGRAM = "telegram", _("Telegram")

    type = models.CharField(
        _("Тип канала"),
        max_length=20,
        choices=ChannelType.choices,
        unique=True,
        help_text=_(
            'Уникальный системный идентификатор канала, например: "email", "sms".'
        ),
    )

    name = models.CharField(
        _("Название канала"),
        max_length=100,
        help_text=_('Человекочитаемое название, например: "Электронная почта".'),
    )

    is_active = models.BooleanField(
        _("Активен"),
        default=True,
        help_text=_(
            "Если выключено — канал нельзя использовать даже если у пользователя он активен."
        ),
    )

    created_at = models.DateTimeField(_("Создан"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Обновлён"), auto_now=True)

    class Meta:
        verbose_name = _("Канал уведомлений")
        verbose_name_plural = _("Каналы уведомлений")
        ordering = ["type"]

    def __str__(self):
        return f"{self.name} ({self.type})"


class ChannelConfig(models.Model):
    """
    Конфигурация подключения к внешнему провайдеру для конкретного типа канала.
    Например: SendGrid для email, Twilio для SMS, Bot Token для Telegram.
    """

    channel = models.ForeignKey(
        NotificationChannel,
        on_delete=models.CASCADE,
        verbose_name=_("Канал"),
        related_name="configs",
        help_text=_("Тип канала, для которого применяется эта конфигурация."),
    )

    name = models.CharField(
        _("Название конфигурации"),
        max_length=100,
        help_text=_(
            'Например: "SendGrid Production", "Twilio Fallback", "Мой Telegram-бот"'
        ),
    )

    config = models.JSONField(
        _("Конфигурация"),
        default=dict,
        help_text=_(
            "JSON-объект с настройками для провайдера. Например: "
            '{"api_key": "sk-...", "from_email": "noreply@example.com"} '
            'или {"bot_token": "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"}'
        ),
    )

    is_active = models.BooleanField(
        _("Активен"),
        default=True,
        help_text=_(
            "Только один активный конфиг разрешён на тип канала. Используется для отправки."
        ),
    )

    created_at = models.DateTimeField(_("Создан"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Обновлён"), auto_now=True)

    class Meta:
        verbose_name = _("Конфигурация канала")
        verbose_name_plural = _("Конфигурации каналов")
        ordering = ["channel", "name"]

        # 🔥 Главное ограничение: только один is_active=True на channel
        constraints = [
            models.UniqueConstraint(
                fields=["channel"],
                condition=models.Q(is_active=True),
                name="unique_active_config_per_channel",
                violation_error_message=_(
                    "Для этого типа канала уже есть активная конфигурация. "
                    "Сначала деактивируйте её, если хотите активировать другую."
                ),
            )
        ]

    def __str__(self):
        status = "✓ Активен" if self.is_active else "✗ Неактивен"
        return f"{self.name} ({self.channel.name}) — {status}"

    @classmethod
    def get_active_config(cls, channel_type):
        """Безопасный — возвращает None, если не найден."""
        try:
            channel = NotificationChannel.objects.get(type=channel_type)
            config = cls.objects.get(channel=channel, is_active=True)
            return config.config
        except (NotificationChannel.DoesNotExist, cls.DoesNotExist):
            return None

    @classmethod
    def get_active_config_or_raise(cls, channel_type):
        """Строгий — бросает исключение, если не найден."""
        config = cls.get_active_config(channel_type)
        if config is None:
            raise Exception(f"Активная конфигурация для канала '{channel_type}' не найдена")
        return config


class UserNotificationChannel(models.Model):
    """
    Конкретный способ получения уведомлений для пользователя.
    Например: user1 → email → user1@example.com (активен)
    """

    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        verbose_name=_("Пользователь"),
        related_name="notification_channels",
    )

    channel = models.ForeignKey(
        NotificationChannel,
        on_delete=models.CASCADE,
        verbose_name=_("Тип канала"),
        related_name="user_channels",
    )

    is_active = models.BooleanField(
        _("Активен"),
        default=True,
        help_text=_(
            "Можно ли использовать этот канал для отправки уведомлений этому пользователю."
        ),
    )

    recipient = models.CharField(
        _("Получатель"),
        max_length=255,
        help_text=_(
            "Адрес доставки: email, телефон (+79991234567), telegram_id (123456789) — зависит от типа канала."
        ),
    )

    created_at = models.DateTimeField(_("Создан"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Обновлён"), auto_now=True)

    class Meta:
        verbose_name = _("Канал пользователя")
        verbose_name_plural = _("Каналы пользователей")
        ordering = ["user", "channel"]

        # 🔥 Ограничение: только один активный канал на тип для пользователя
        constraints = [
            models.UniqueConstraint(
                fields=["user", "channel"],
                condition=models.Q(is_active=True),
                name="unique_active_user_channel",
                violation_error_message=_(
                    "У пользователя уже есть активный канал этого типа. "
                    "Сначала деактивируйте его, если хотите добавить новый."
                ),
            )
        ]

    def __str__(self):
        status = "✓" if self.is_active else "✗"
        return f"{self.user} — {self.channel.name}: {self.recipient} {status}"


class DeliveryAttempt(models.Model):
    """
    Попытка доставить сообщение через конкретный канал пользователя.
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("В ожидании")
        SUCCESS = "success", _("Успешно")
        FAILED = "failed", _("Ошибка")

    message = models.ForeignKey(
        "notifications_message.Message",
        on_delete=models.CASCADE,
        related_name="delivery_attempts",
        verbose_name=_("Сообщение"),
    )

    user_channel = models.ForeignKey(
        "UserNotificationChannel",
        on_delete=models.CASCADE,
        verbose_name=_("Канал пользователя"),
        help_text=_("Через какой именно канал и на какой адрес/ID пытаемся отправить."),
    )

    status = models.CharField(
        _("Статус"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    error_message = models.TextField(
        _("Сообщение об ошибке"),
        blank=True,
        help_text=_('Если статус "Ошибка" — здесь причина.'),
    )

    sent_at = models.DateTimeField(
        _("Отправлено в"),
        null=True,
        blank=True,
        help_text=_("Когда была предпринята попытка отправки."),
    )

    external_id = models.CharField(
        _("Внешний ID"),
        max_length=255,
        blank=True,
        help_text=_(
            "ID сообщения у провайдера: message_id в Telegram, sid в Twilio и т.д."
        ),
    )

    created_at = models.DateTimeField(_("Создано"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Обновлено"), auto_now=True)

    class Meta:
        verbose_name = _("Попытка доставки")
        verbose_name_plural = _("Попытки доставки")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Попытка #{self.id} для {self.message} через {self.user_channel.channel.name}"


class DeliveryStrategy(models.Model):
    """
    Стратегия доставки: определяет порядок и количество попыток для каждого типа канала.
    Например: "Срочные уведомления", "Маркетинговые рассылки".
    """

    name = models.CharField(
        _("Название стратегии"),
        max_length=100,
        unique=True,
        help_text=_('Например: "По умолчанию", "Срочные", "Маркетинг"'),
    )

    description = models.TextField(
        _("Описание"), blank=True, help_text=_("Для чего используется эта стратегия.")
    )

    is_default = models.BooleanField(
        _("Стратегия по умолчанию"),
        default=False,
        help_text=_(
            "Будет использоваться, если у сообщения не указана конкретная стратегия."
        ),
    )

    created_at = models.DateTimeField(_("Создана"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Обновлена"), auto_now=True)

    class Meta:
        verbose_name = _("Стратегия доставки")
        verbose_name_plural = _("Стратегии доставки")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_default"],
                condition=models.Q(is_default=True),
                name="unique_default_delivery_strategy",
                violation_error_message=_(
                    "Может существовать только одна стратегия по умолчанию. "
                    "Сначала отключите текущую стратегию по умолчанию."
                ),
            )
        ]

    def __str__(self):
        return self.name
    
    @classmethod
    def get_default(cls):
        return cls.objects.filter(is_default=True).first()


class DeliveryStep(models.Model):
    """
    Шаг в стратегии доставки: какой канал и сколько попыток.
    Порядок определяется полем `order`.
    """

    strategy = models.ForeignKey(
        DeliveryStrategy,
        on_delete=models.CASCADE,
        related_name="steps",
        verbose_name=_("Стратегия"),
    )

    channel = models.ForeignKey(
        NotificationChannel, on_delete=models.CASCADE, verbose_name=_("Канал")
    )

    max_attempts = models.PositiveSmallIntegerField(
        _("Максимум попыток"),
        default=1,
        help_text=_(
            "Сколько раз пытаться отправить через этот канал, прежде чем перейти к следующему."
        ),
    )

    order = models.PositiveSmallIntegerField(
        _("Порядок"),
        default=0,
        help_text=_("Чем меньше число — тем раньше используется."),
    )

    class Meta:
        verbose_name = _("Шаг доставки")
        verbose_name_plural = _("Шаги доставки")
        ordering = ["strategy", "order"]
        unique_together = ["strategy", "channel"]  # Один канал — один шаг в стратегии

    def __str__(self):
        return f"{self.channel.name} (x{self.max_attempts}) — шаг {self.order}"
