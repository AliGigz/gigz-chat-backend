from logging import getLogger
from django.db import transaction
from rest_framework.exceptions import ValidationError
from ..utils.cache import invalidate_public_chats, invalidate_user_chats
from ..utils.notification import notify_users
from ..models.chat import Chat
from ..models.member import ChatMember
from ..selectors.private_chat_selectors import PrivateChatSelector


logger = getLogger(__name__)

class PrivateChatService:
    @staticmethod
    @transaction.atomic
    def create(user, other_user):
        if user == other_user:
            raise ValidationError('You cannot create a private chat with yourself.')

        existing_chat = PrivateChatSelector.get_existing_chat(user, other_user)
        if existing_chat:
            return existing_chat, False

        chat = Chat.objects.create(owner=user, type=Chat.ChatType.PRIVATE)

        ChatMember.objects.bulk_create([ChatMember(chat=chat, user=user), ChatMember(chat=chat, user=other_user)])

        # after creating chat + members:
        user_ids = [user.pk, other_user.pk]
        payload = {
            'type': 'chat_list_update',
            'event': 'chat_created',
            'chat_id': chat.id,
            'chat_type': Chat.ChatType.PRIVATE,
        }
        transaction.on_commit(lambda: notify_users(user_ids, payload))

        transaction.on_commit(lambda: invalidate_user_chats(user.pk))
        transaction.on_commit(lambda: invalidate_user_chats(other_user.pk))
        transaction.on_commit(lambda: invalidate_public_chats())

        logger.info('A private chat between users with ids of %s was created', user_ids)

        return chat, True
