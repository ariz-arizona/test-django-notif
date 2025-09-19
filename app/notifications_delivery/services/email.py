from django.conf import settings
from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class EmailService:
    @staticmethod
    def send_email(message, to_email: str):
        """
        Заглушка отправки email.
        Использует message.subject и message.body.
        """
        config = ChannelConfig.get_active_config_or_raise(
            NotificationChannel.ChannelType.EMAIL
        )

        from_email = config.get("from_email") or "noreply@example.com"

        status = config.get("status")
        if status and status == "error":
            logger.info(f"Отклонено по данным конфига")
            return False

        logger.info(
            f"📧 Отправлено письмо на {to_email} (From: {from_email}) — "
            f"Тема: {message.subject[:50]}... — Тело: {message.body[:100]}..."
        )

        return True
