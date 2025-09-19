# tasks.py
from celery import shared_task
from server.logger import logger
from .services.delivery_manager import DeliveryManager  


@shared_task(bind=True, max_retries=3)
def deliver_message_task(self, message_id):
    """
    Асинхронная задача Celery для доставки сообщения.
    """
    from notifications_message.models import Message 
    
    try:
        message = Message.objects.select_related("user").get(id=message_id)
        logger.info(f"📬 Задача Celery: начинаем доставку сообщения #{message_id}")

        manager = DeliveryManager(message=message, user=message.user)
        success = manager.execute()

        if success:
            logger.info(f"✅ Сообщение #{message_id} успешно доставлено")
        else:
            logger.warning(f"⚠️  Сообщение #{message_id} не удалось доставить ни через один канал")

    except Message.DoesNotExist:
        logger.error(f"❌ Сообщение с id={message_id} не найдено")
        return False
    except Exception as exc:
        logger.error(f"❌ Необработанная ошибка в deliver_message_task: {exc}")
        # Можно повторить задачу
        raise self.retry(exc=exc, countdown=60)  # повтор через 60 секунд