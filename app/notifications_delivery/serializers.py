from rest_framework import serializers
from .models import DeliveryAttempt

class DeliveryAttemptSerializer(serializers.ModelSerializer):
    channel_name = serializers.CharField(
        source='user_channel.channel.name',
        read_only=True,
        help_text="Название канала (email, telegram и т.д.)"
    )
    channel_type = serializers.CharField(
        source='user_channel.channel.channel_type',
        read_only=True,
        help_text="Тип канала"
    )
    recipient = serializers.CharField(
        source='user_channel.destination',
        read_only=True,
        help_text="Конкретный адрес/ID получателя (email, telegram_id и т.д.)"
    )

    class Meta:
        model = DeliveryAttempt
        fields = [
            'id',
            'status',
            'error_message',
            'sent_at',
            'external_id',
            'created_at',
            'updated_at',
            'channel_name',
            'channel_type',
            'recipient',
        ]