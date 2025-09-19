import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr

from server.logger import logger
from ..models import ChannelConfig, NotificationChannel


class EmailService:
    @staticmethod
    def send_email(message, to_email: str):
        """
        Отправка email через SMTP.
        Использует message.subject и message.body.
        Конфиг должен содержать SMTP-настройки и from_email.
        """
        try:
            # Получаем активную конфигурацию для EMAIL
            config = ChannelConfig.get_active_config_or_raise(
                NotificationChannel.ChannelType.EMAIL
            )
        except Exception as e:
            logger.error(f"❌ Не удалось получить конфиг Email: {e}")
            return False

        # Проверка статуса конфига
        status = config.get("status")
        if status == "error":
            logger.info("❌ Отклонено по данным конфига (статус = error)")
            return False

        # Обязательные параметры
        from_email = config.get("from_email")
        smtp_host = config.get("smtp_host")
        smtp_port = config.get("smtp_port")
        smtp_user = config.get("smtp_user")
        smtp_password = config.get("smtp_password")

        if not all([from_email, smtp_host, smtp_port]):
            logger.error(
                "❌ Недостаточно SMTP-настроек в конфиге. Требуются: "
                "from_email, smtp_host, smtp_port"
            )
            return False

        # Опционально: имя отправителя
        from_name = config.get("from_name", "")

        # Создаём письмо
        msg = MIMEMultipart("alternative")
        msg["Subject"] = message.subject
        msg["From"] = formataddr((from_name, from_email)) if from_name else from_email
        msg["To"] = to_email

        # Добавляем plain и/или HTML часть
        part_plain = MIMEText(message.body, "plain", "utf-8")
        msg.attach(part_plain)

        # Если хочешь поддержку HTML — можно добавить:
        # part_html = MIMEText("<p>HTML версия</p>", "html", "utf-8")
        # msg.attach(part_html)

        try:
            # Подключаемся к SMTP-серверу
            server = smtplib.SMTP(smtp_host, smtp_port)
            server.set_debuglevel(0)  # 1 — если нужно логировать SMTP-диалог

            # Если порт 587 — включаем TLS
            if smtp_port == 587:
                server.starttls()

            # Аутентификация, если указаны логин/пароль
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)

            # Отправляем письмо
            server.sendmail(from_email, to_email, msg.as_string())
            server.quit()

            logger.info(
                f"✅ Успешно отправлено письмо на {to_email} (From: {from_email}) — "
                f"Тема: {message.subject[:50]}..."
            )
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error(f"❌ Ошибка аутентификации SMTP при отправке на {to_email}")
            return False
        except smtplib.SMTPRecipientsRefused:
            logger.error(f"❌ Адрес {to_email} отклонён SMTP-сервером")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"❌ Ошибка SMTP при отправке email: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при отправке email: {e}")
            return False
