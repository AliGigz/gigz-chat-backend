from logging import getLogger
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from ..permissions.chat import can_post_in_chat
from ..tasks.message_tasks import send_scheduled_message, add_message_to_index, delete_message_from_index
from ..models.message import Message, TextContent, MediaContent
from ..permissions.chat import can_post_in_chat
from ..selectors.member_selector import MemberSelector


logger = getLogger(__name__)

class MessageService:
    @staticmethod
    @transaction.atomic
    def create(chat, user, data):
        is_member = MemberSelector.is_active_member(chat_id=chat.id, user=user)
        if not is_member:
            raise PermissionDenied('You are not an active member of this chat.')

        if not can_post_in_chat(chat, user):
            raise PermissionDenied('You are not allowed to post in this chat.')

        scheduled_at = data.get('scheduled_at')
        if scheduled_at and scheduled_at <= timezone.now():
            raise ValidationError('Scheduled time must be in the future.')

        text = data.get('text')
        images = data.get('images') or []
        videos = data.get('videos') or []

        if not (text and text.strip()) and not images and not videos:
            raise ValidationError('Message must contain text or media.')

        reply_to = data.get('reply_to')
        if reply_to:
            if reply_to.chat_id != chat.id:
                raise ValidationError('Reply message must belong to the same chat.')
            if reply_to.is_deleted or not reply_to.sent:
                raise ValidationError('Cannot reply to this message.')

        message = Message.objects.create(chat=chat, sender=user, scheduled_at=scheduled_at, sent=not scheduled_at, reply_to=reply_to)

        if text and text.strip():
            TextContent.objects.create(message=message, text=text.strip())

        media_objects = [MediaContent(message=message, image=image) for image in images]
        media_objects += [MediaContent(message=message, video=video) for video in videos]

        if media_objects:
            MediaContent.objects.bulk_create(media_objects)

        if scheduled_at:
            transaction.on_commit(
                lambda: send_scheduled_message.apply_async(
                    args=[message.pk],
                    eta=scheduled_at,
                )
            )

        add_message_to_index.apply_async(args=[message.id], countdown=5)

        logger.info('A new message with id of %s was created in chat with id of %s', message.id, chat.id)

        return message

    @staticmethod
    @transaction.atomic
    def update(user, message, text):
        if message.sender_id != user.pk:
            raise PermissionDenied('Only the message owner can update the message.')

        if not (text and text.strip()):
            raise ValidationError('Message must contain text.')

        TextContent.objects.create(message=message, text=text.strip())

        message.is_edited = True
        message.date_updated = timezone.now()
        message.save(update_fields=['is_edited', 'date_updated'])
        message.refresh_from_db()

        add_message_to_index.apply_async(args=[message.id], countdown=5)

        logger.info('Message with id of %s was updated', message.id)

        return message

    @staticmethod
    @transaction.atomic
    def delete(user, message):
        if message.sender_id != user.pk:
            raise PermissionDenied('Only the message sender can delete the message.')
        message.is_deleted = True
        message.save(update_fields=['is_deleted'])
        message.refresh_from_db()

        delete_message_from_index.apply_async(args=[message.id], countdown=5)

        logger.info('Message with id of %s was removed', message.id)

        return message

    @staticmethod
    @transaction.atomic
    def delete_media_contents(user, media):
        message = media.message
        if message.sender_id != user.pk:
            raise PermissionDenied('Only message sender can remove message media')

        if message.is_deleted or media.is_deleted:
            raise ValidationError('Media has already been deleted.')

        media.is_deleted = True
        media.save(update_fields=['is_deleted'])
        message.save()

        logger.info('Media was removed from message with id of %s', message.id)

        return message

    @staticmethod
    @transaction.atomic
    def mark_as_seen(user, message):
        if message.sender_id == user.pk:
            raise ValidationError('Sender cannot mark their own message as seen.')

        if message.is_deleted:
            raise ValidationError('Cannot mark a deleted message as seen.')

        if not MemberSelector.is_active_member(chat_id=message.chat_id, user=user):
            raise PermissionDenied('You are not an active member of this chat.')

        message.is_seen = True
        message.save(update_fields=['is_seen'])
        message.refresh_from_db()

        logger.info('Message with id of %s was marked as seen.', message.id)

        return message
