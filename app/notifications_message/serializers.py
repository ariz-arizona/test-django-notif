# serializers.py

from rest_framework import serializers
from django.contrib.auth import get_user_model

from notifications_delivery.serializers import DeliveryAttemptSerializer
from .models import Message, MessageTemplate

User = get_user_model()


class MessageCreateSerializer(serializers.ModelSerializer):
    # Явно указываем поля — DRF подхватит их автоматически
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="user",
        help_text="ID пользователя, которому отправляется сообщение",
    )
    template_id = serializers.PrimaryKeyRelatedField(
        queryset=MessageTemplate.objects.filter(is_active=True),
        source="template",
        help_text="ID активного шаблона сообщения",
    )
    context = serializers.JSONField(help_text="Контекст для рендеринга шаблона")

    class Meta:
        model = Message
        fields = ["user_id", "template_id", "context", "delivery_strategy"]
        read_only_fields = ["status", "created_at", "updated_at", "subject", "body"]


class MessageReadSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    template_id = serializers.IntegerField(source="template.id", read_only=True)
    context = serializers.JSONField(read_only=True)
    delivery_strategy = serializers.CharField(read_only=True)
    delivery_attempts = DeliveryAttemptSerializer(many=True, read_only=True)
    final_status = serializers.SerializerMethodField(
        help_text="Результирующий статус после всех попыток доставки"
    )

    class Meta:
        model = Message
        fields = [
            "id",
            "user_id",
            "template_id",
            "context",
            "delivery_strategy",
            "subject",
            "body",
            "status",  # текущий статус сообщения
            "final_status",  # результирующий статус (после всех попыток)
            "delivery_attempts",
            "created_at",
            "updated_at",
        ]

    def get_final_status(self, obj):
        """
        Возвращает финальный статус на основе последней попытки доставки.
        Можно адаптировать логику под твою бизнес-логику.
        """
        last_attempt = obj.delivery_attempts.order_by("-created_at").first()
        if last_attempt:
            return last_attempt.status
        return obj.status  # если попыток нет — возвращаем статус самого сообщения
