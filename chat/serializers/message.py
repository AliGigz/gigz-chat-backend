from rest_framework import serializers
from rest_framework.serializers import ModelSerializer, PrimaryKeyRelatedField, CharField
from ..models.chat import Chat
from ..models.message import TextContent, MediaContent, Message
from ..validators.message import validate_video


class TextContentSerializer(ModelSerializer):
    class Meta:
        model = TextContent
        fields = ['id', 'text', 'date_created']


class MediaContentSerializer(ModelSerializer):
    class Meta:
        model = MediaContent
        fields = ['id', 'image', 'video', 'date_created']


class ReplyToMessageSerializer(ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'text', 'date_created', 'sender_id']
        read_only_fields = ['id', 'text', 'date_created', 'sender_id']

class MessageSerializer(ModelSerializer):
    media_contents = MediaContentSerializer(read_only=True, many=True)
    chat_id = PrimaryKeyRelatedField(queryset=Chat.objects.all(), source='chat')
    sender_id = PrimaryKeyRelatedField(source='sender', read_only=True)
    sender_username = CharField(source='sender.username', read_only=True)
    text = CharField(required=False, allow_blank=True, default='')
    images = serializers.ListField(
        child=serializers.ImageField(),
        required=False,
        allow_empty=True,
        write_only=True,
    )
    videos = serializers.ListField(
        child=serializers.FileField(validators=[validate_video]),
        required=False,
        allow_empty=True,
        write_only=True,
    )
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True, write_only=True)
    reply_to = ReplyToMessageSerializer(read_only=True)
    reply_to_id = PrimaryKeyRelatedField(queryset=Message.objects.all(), source='reply_to', required=False, allow_null=True)

    class Meta:
        model = Message
        fields = [
            'id', 'chat_id', 'sender_id', 'sender_username', 'text',
            'media_contents', 'images', 'videos', 'scheduled_at',
            'date_created', 'is_seen', 'is_edited', 'reply_to', 'reply_to_id',
        ]
        read_only_fields = [
            'id', 'sender_id', 'sender_username', 'media_contents',
            'date_created', 'is_seen', 'is_edited', 'reply_to'
        ]
        write_only_fields = ['reply_to_id',]
