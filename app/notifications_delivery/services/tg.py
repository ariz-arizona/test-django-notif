import requests
from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class TelegramService:
    @staticmethod
    def send_telegram(message, chat_id: str):
        """
        Отправка Telegram-сообщения.
        Использует message.body.
        """
        try:
            config = ChannelConfig.get_active_config_or_raise(
                NotificationChannel.ChannelType.TELEGRAM
            )
        except Exception as e:
            logger.error(f"❌ Не удалось получить конфиг Telegram: {e}")
            return False
        
        # Проверка статуса конфига
        status = config.get("status")
        if status == "error":
            logger.info("❌ Отклонено по данным конфига (статус = error)")
            return False

        # Получение токена
        token = config.get("token")
        if not token:
            logger.error("❌ Токен Telegram не найден в конфиге")
            return False

        # Формируем URL API
        url = f"https://api.telegram.org/bot{token}/sendMessage"

        # Подготавливаем данные для отправки
        payload = {
            "chat_id": chat_id,
            "text": message.body,
            "parse_mode": "HTML"  # опционально, если используешь разметку
        }

        try:
            # Отправляем POST-запрос
            response = requests.post(url, json=payload, timeout=10)

            # Проверяем HTTP-статус
            if response.status_code != 200:
                logger.error(
                    f"❌ Telegram API вернул ошибку: {response.status_code} — {response.text[:200]}"
                )
                return False

            # Проверяем успешность по JSON-ответу (поле "ok")
            result = response.json()
            if not result.get("ok"):
                error_description = result.get("description", "Неизвестная ошибка")
                logger.error(f"❌ Ошибка Telegram API: {error_description}")
                return False

            logger.info(
                f"✅ Успешно отправлено Telegram сообщение в чат {chat_id}: {message.body[:50]}..."
            )
            return True

        except requests.exceptions.Timeout:
            logger.error(f"❌ Таймаут при отправке Telegram сообщения в чат {chat_id}")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Ошибка сети при отправке Telegram сообщения: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при отправке Telegram сообщения: {e}")
            return False

        return True