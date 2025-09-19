# serializers.py

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Message, MessageTemplate

User = get_user_model()

class MessageCreateSerializer(serializers.ModelSerializer):
    # Явно указываем поля — DRF подхватит их автоматически
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='user',
        help_text='ID пользователя, которому отправляется сообщение'
    )
    template_id = serializers.PrimaryKeyRelatedField(
        queryset=MessageTemplate.objects.filter(is_active=True),
        source='template',
        help_text='ID активного шаблона сообщения'
    )
    context = serializers.JSONField(
        help_text='Контекст для рендеринга шаблона'
    )

    class Meta:
        model = Message
        fields = ['user_id', 'template_id', 'context', 'delivery_strategy']
        read_only_fields = ['status', 'created_at', 'updated_at', 'subject', 'body']
