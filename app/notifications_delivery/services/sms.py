import requests
from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class SMSService:
    @staticmethod
    def send_sms(message, to_phone: str):
        """
        Отправка SMS через Textbelt API.
        to_phone уже передан извне (например, из UserNotificationChannel.recipient).
        Ключ API берётся из ChannelConfig.
        """
        try:
            # Получаем активную конфигурацию для SMS
            config = ChannelConfig.get_active_config_or_raise(
                NotificationChannel.ChannelType.SMS
            )
        except Exception as e:
            logger.error(f"❌ Не удалось получить конфиг SMS: {e}")
            return False

        # Проверка статуса конфига
        status = config.get("status")
        if status == "error":
            logger.info("❌ Отклонено по данным конфига (статус = error)")
            return False

        # Получение API-ключа (ожидаем поле "key" или "api_key")
        api_key = config.get("key") or config.get("api_key")
        if not api_key:
            logger.error("❌ API-ключ для SMS не найден в конфиге (ожидался 'key' или 'api_key')")
            return False

        # URL Textbelt API
        url = "https://textbelt.com/text"

        # Подготавливаем данные для отправки
        payload = {
            "phone": to_phone,
            "message": message.body,
            "key": api_key,
        }

        try:
            # Отправляем POST-запрос
            response = requests.post(url, data=payload, timeout=10)

            # Проверяем HTTP-статус
            if response.status_code != 200:
                logger.error(
                    f"❌ Textbelt API вернул ошибку: {response.status_code} — {response.text[:200]}"
                )
                return False

            # Парсим JSON-ответ
            result = response.json()

            # Textbelt возвращает {"success": true/false, "textId": ..., "quotaRemaining": ...}
            if not result.get("success"):
                error_msg = result.get("error", "Неизвестная ошибка Textbelt")
                logger.error(f"❌ Ошибка Textbelt API: {error_msg}")
                return False

            quota = result.get("quotaRemaining", "N/A")
            logger.info(
                f"✅ Успешно отправлено SMS на {to_phone}: {message.body[:50]}... "
                f"(квота осталась: {quota})"
            )
            return True

        except requests.exceptions.Timeout:
            logger.error(f"❌ Таймаут при отправке SMS на {to_phone}")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Ошибка сети при отправке SMS: {e}")
            return False
        except ValueError as e:  # если не удалось распарсить JSON
            logger.error(f"❌ Некорректный ответ от Textbelt API: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при отправке SMS: {e}")
            return False