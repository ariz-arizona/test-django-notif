# views.py
import json
from django.contrib.auth import get_user_model

from rest_framework import status, viewsets, serializers
from rest_framework.response import Response

from server.logger import logger
from notifications_delivery.tasks import deliver_message_task

from .models import Message
from .serializers import MessageCreateSerializer, MessageReadSerializer
from .services.render_message import render_message_from_template

User = get_user_model()


class MessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления сообщениями.
    - POST   /api/messages/ — создать сообщение → запускает доставку.
    - GET    /api/messages/ — список сообщений.
    - GET    /api/messages/{id}/ — детали сообщения (опционально).
    """
    queryset = Message.objects.select_related('user', 'template').order_by('-created_at')
    serializer_class = MessageCreateSerializer
    
    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return MessageReadSerializer
        return MessageCreateSerializer
    
    def perform_create(self, serializer):
        """
        Переопределяем, чтобы:
        1. Подготовить контекст (вставить username, если не передан).
        2. Применить рендеринг шаблона ДО сохранения.
        3. Сохранить объект.
        4. Запустить Celery-задачу.
        """
        # Получаем validated_data
        context = serializer.validated_data.get("context") or {}

        # Подставляем username, если не передан
        if "username" not in context:
            user_id = self.request.data.get("user_id")
            if user_id:
                try:
                    user = User.objects.get(id=user_id)
                    context["username"] = user.username
                except User.DoesNotExist:
                    logger.warning(f"Пользователь с id={user_id} не найден для подстановки username")

        serializer.validated_data["context"] = context

        # Создаём объект, но пока не сохраняем в БД
        message = Message(**serializer.validated_data)

        # Рендерим шаблон
        try:
            render_message_from_template(message)
        except ValueError as e:
            raise serializers.ValidationError({"error": str(e)})
        except Exception as e:
            logger.error(f"Ошибка рендеринга шаблона: {e}")
            raise serializers.ValidationError({"error": f"Ошибка рендеринга: {str(e)}"})

        # Сохраняем объект
        message.save()

        # Запускаем асинхронную доставку
        deliver_message_task.delay(message.id)
        logger.info(f"Создано сообщение #{message.id}, задача доставки запущена.")

        # Подменяем сериализованный объект — теперь с id и всеми полями
        serializer.instance = message

    def create(self, request, *args, **kwargs):
        """
        Переопределяем create, чтобы вернуть красивый ответ с id и статусом.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        # Формируем ответ вручную, как в APIView
        message = serializer.instance
        return Response(
            {
                "id": message.id,
                "user_id": message.user.id,
                "template_id": message.template.id,
                "subject": message.subject,
                "body": message.body,
                "status": message.status,
                "created_at": message.created_at,
            },
            status=status.HTTP_201_CREATED,
        )

    def list(self, request, *args, **kwargs):
        """
        GET /api/messages/ — список сообщений.
        Можно расширить с пагинацией, фильтрами и т.д.
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)