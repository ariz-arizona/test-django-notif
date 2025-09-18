from django.conf import settings
from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class SMSService:
    @staticmethod
    def send_sms(message, to_phone: str):
        """
        Заглушка отправки SMS.
        Использует только message.body.
        """
        config = ChannelConfig.get_active_config_or_raise(
            NotificationChannel.ChannelType.SMS
        )

        logger.info(
            f"📱 Отправлено SMS на {to_phone}: {message.body[:50]}..."
        )

        return True