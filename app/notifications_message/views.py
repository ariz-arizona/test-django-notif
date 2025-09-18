# views.py
import json
from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from server.logger import logger

from .models import Message
from .serializers import MessageCreateSerializer
from .services.render_message import render_message_from_template

User = get_user_model()


class MessageCreateView(APIView):
    """
    Создание сообщения на основе шаблона.
    DRF автоматически использует serializer_class для валидации.
    """

    serializer_class = MessageCreateSerializer  # ← DRF подхватит это!

    def post(self, request, *args, **kwargs):
        # DRF не вызывает автоматически is_valid() в APIView — делаем вручную
        serializer = self.serializer_class(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        context = serializer.validated_data.get("context", {})
        if context is None:
            context = {}
        if "username" not in context:
            user_id = request.data.get("user_id")
            try:
                user = User.objects.get(id=user_id)
                context["username"] = user.username
            except User.DoesNotExist:
                logger.info("username не найден")
                
        serializer.validated_data['context'] = context
                
        # Создаём logger,info(serializer.validated_dataбъект без сохранения
        message = Message(**serializer.validated_data)
        # Применяем бизнес-логику через сервис
        try:
            render_message_from_template(message)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {"error": f"Ошибка рендеринга: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Сохраняем
        message.save()

        # Возвращаем ответ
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
