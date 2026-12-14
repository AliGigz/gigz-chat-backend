from logging import getLogger
from django.db import transaction
from rest_framework.exceptions import ValidationError
from ..models.chat import Chat
from ..models.member import ChatMember, ChatAdmin
from ..utils.cache import invalidate_public_chats, invalidate_user_chats
from ..utils.notification import notify_users


logger = getLogger(__name__)

class ChatService:
    @staticmethod
    @transaction.atomic
    def delete(chat: Chat, user):
        # get members
        member_ids = list(
            ChatMember.objects.filter(
                chat=chat, is_deleted=False, left_at__isnull=True
            ).values_list('user_id', flat=True)
        )

        if chat.owner != user:
            raise ValidationError('Only the owner can delete the chat.')

        chat.is_deleted = True
        chat.save(update_fields=['is_deleted'])

        # Delete chat from member's browser
        transaction.on_commit(lambda: notify_users(member_ids, {
            'type': 'chat_list_update',
            'event': 'chat_deleted',
            'chat_id': chat.pk,
        }))
        transaction.on_commit(lambda: invalidate_user_chats(user.id))
        for member_id in member_ids:
            transaction.on_commit(lambda mid=member_id: invalidate_user_chats(mid))
        transaction.on_commit(lambda: invalidate_public_chats())

        logger.info('chat with id of %s was deleted', chat.id)

        return chat

    @staticmethod
    @transaction.atomic
    def create(user, data):
        chat = Chat.objects.create(owner=user, **data)
        member = ChatMember.objects.create(chat=chat, user=user)
        ChatAdmin.objects.create(member=member, role=ChatAdmin.Role.OWNER)

        # Add chat to member's browser
        transaction.on_commit(lambda: notify_users([user.id], {
            'type': 'chat_list_update',
            'event': 'chat_created',
            'chat_id': chat.id,
            'chat_type': chat.type,
        }))

        transaction.on_commit(lambda: invalidate_user_chats(user.id))
        transaction.on_commit(lambda: invalidate_public_chats())

        logger.info('chat with id of %s is created', chat.id)

        return chat

