from celery import shared_task
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone
from ..models.message import Message
from ..serializers.message import MessageSerializer
from ..search.indexer import index_message, delete_message_from_index


@shared_task
def add_message_to_index(message_id):
    transaction.on_commit(lambda: index_message(
        Message.objects.select_related('chat', 'sender').prefetch_related('text_contents').get(pk=message_id)
    ))

@shared_task
def delete_message_from_index(message_id):
    transaction.on_commit(lambda: delete_message_from_index(message_id))

@shared_task
def send_scheduled_message(message_id):
    with transaction.atomic():
        try:
            message = (
                Message.objects
                .select_for_update()
                .select_related('chat', 'sender')
                .get(
                    pk=message_id,
                    is_deleted=False,
                )
            )
        except Message.DoesNotExist:
            return

        if message.sent:
            return

        if not message.scheduled_at:
            return

        if message.scheduled_at > timezone.now():
            transaction.on_commit(
                lambda: send_scheduled_message.apply_async(
                    args=[message_id],
                    eta=message.scheduled_at,
                )
            )
            return

        message.sent = True
        message.save(update_fields=['sent'])

        message_data = MessageSerializer(message).data
        chat_id = message.chat_id

        transaction.on_commit(lambda: async_to_sync(get_channel_layer().group_send)(
                f'chat_{chat_id}',
                {
                    'type': 'chat.message',
                    'data': message_data,
                },
            )
        )
