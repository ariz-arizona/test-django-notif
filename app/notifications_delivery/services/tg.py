from django.conf import settings
from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class TelegramService:
    @staticmethod
    def send_telegram(message, chat_id: str):
        """
        Заглушка отправки Telegram.
        Использует только message.body.
        """
        config = ChannelConfig.get_active_config_or_raise(
            NotificationChannel.ChannelType.TELEGRAM
        )
        
        status = config.get("status")
        if status and status == "error":
            logger.info(f"Отклонено по данным конфига")
            return False

        logger.info(
            f"💬 Отправлено Telegram сообщение в чат {chat_id}: {message.body[:50]}..."
        )

        return True