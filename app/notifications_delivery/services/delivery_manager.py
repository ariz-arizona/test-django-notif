import time
from django.db import transaction
from server.logger import logger
from notifications_delivery.models import (
    UserNotificationChannel,
    DeliveryAttempt,
    DeliveryStrategy,
    NotificationChannel,
)
from .email import EmailService
from .sms import SMSService
from .tg import TelegramService


class DeliveryManager:
    """
    Управляет процессом доставки сообщения пользователю
    согласно заданной стратегии.
    """
    

    # Маппинг: тип канала → функция отправки
    SERVICE_MAP = {
        NotificationChannel.ChannelType.EMAIL: EmailService.send_email,
        NotificationChannel.ChannelType.SMS: SMSService.send_sms,
        NotificationChannel.ChannelType.TELEGRAM: TelegramService.send_telegram,
    }

    def __init__(self, message, user, strategy=None):
        """
        :param message: экземпляр Message
        :param user: экземпляр User
        :param strategy: DeliveryStrategy (опционально, иначе берётся default)
        """
        self.message = message
        self.user = user
        self.strategy = strategy or DeliveryStrategy.get_default()

        if not self.strategy:
            raise ValueError(
                "Не указана стратегия доставки и не найдена стратегия по умолчанию"
            )

    def execute(self):
        """
        Выполняет доставку сообщения по шагам стратегии.
        Возвращает True, если хотя бы одна попытка успешна.
        Обновляет статус message в БД.
        """
        steps = self.strategy.steps.select_related("channel").order_by("order")
        overall_success = False

        logger.info(
            f"🚀 Начинаем доставку сообщения #{self.message.id} для {self.user} "
            f"по стратегии '{self.strategy.name}'"
        )

        for step in steps:
            channel_type = step.channel.type
            channel_name = step.channel.name

            # Получаем активный канал пользователя для этого типа
            user_channel = UserNotificationChannel.objects.filter(
                user=self.user, channel=step.channel, is_active=True
            ).first()

            if not user_channel:
                logger.debug(
                    f"⏭️  Пропуск шага {step.order}: у пользователя нет активного канала '{channel_name}'"
                )
                continue

            logger.info(
                f"▶️  Шаг {step.order}: попытка доставки через {channel_name} "
                f"на {user_channel.recipient} (макс. попыток: {step.max_attempts})"
            )

            # Пытаемся отправить до max_attempts раз
            for attempt_num in range(1, step.max_attempts + 1):
                logger.debug(f"  → Попытка {attempt_num}/{step.max_attempts}")

                # Создаём запись о попытке ДО отправки — важно для аудита
                delivery_attempt = DeliveryAttempt.objects.create(
                    message=self.message,
                    user_channel=user_channel,
                    status=DeliveryAttempt.Status.PENDING,
                )

                try:
                    # Получаем функцию отправки для этого типа канала
                    send_func = self.SERVICE_MAP.get(channel_type)
                    if not send_func:
                        raise ValueError(f"Неизвестный тип канала: {channel_type}")

                    # Вызываем сервис отправки — он может выбросить исключение
                    success = send_func(self.message, user_channel.recipient)

                    # Если сервис вернул True — считаем успехом
                    if success:
                        delivery_attempt.status = DeliveryAttempt.Status.SUCCESS
                        delivery_attempt.save()
                        logger.info(
                            f"✅ Успешно доставлено через {channel_name} на {user_channel.recipient} "
                            f"(попытка {attempt_num})"
                        )

                        # Обновляем статус сообщения
                        self.message.status = self.message.Status.SENT
                        self.message.save()

                        overall_success = True
                        # Можно выйти или продолжить — пока выходим при первом успехе
                        return True
                    else:
                        # Сервис вернул False — не исключение, но и не успех
                        delivery_attempt.status = DeliveryAttempt.Status.FAILED
                        delivery_attempt.error_message = "Сервис отправки вернул False"
                        delivery_attempt.save()
                        logger.warning(
                            f"⚠️  Попытка {attempt_num} не удалась (сервис вернул False) — "
                            f"продолжаем..."
                        )

                except Exception as e:
                    # Любая ошибка в сервисе — ловим, логируем, сохраняем
                    delivery_attempt.status = DeliveryAttempt.Status.FAILED
                    delivery_attempt.error_message = str(e)[
                        :500
                    ]  # обрезаем для безопасности БД
                    delivery_attempt.save()

                    logger.error(
                        f"❌ Ошибка при отправке через {channel_name} на {user_channel.recipient} "
                        f"(попытка {attempt_num}): {e}"
                    )

                    # Если это не последняя попытка — продолжаем
                    if attempt_num < step.max_attempts:
                        continue
                    else:
                        # Последняя попытка на этом шаге — переходим к следующему шагу
                        break

        # Если ни одна попытка не удалась — помечаем сообщение как FAILED
        if not overall_success:
            self.message.status = self.message.Status.FAILED
            self.message.save()
            logger.info(
                f"🔚 Доставка сообщения #{self.message.id} не удалась ни через один канал"
            )

        return overall_success
