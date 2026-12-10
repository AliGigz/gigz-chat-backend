from logging import getLogger
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from users.models import CustomUser
from ..models.chat import Chat
from ..models.member import ChatMember
from ..permissions.chat import can_manage_chat
from ..utils.notification import notify_user, notify_users


logger = getLogger(__name__)

class MemberService:
    @staticmethod
    @transaction.atomic
    def create(user_id, chat_id, requester):
        try:
            chat = Chat.objects.get(pk=chat_id)
        except Chat.DoesNotExist:
            raise ValidationError('Chat does not exist.')
        try:
            user = CustomUser.objects.get(pk=user_id)
        except CustomUser.DoesNotExist:
            raise ValidationError('User does not exist.')

        if chat.type == Chat.ChatType.PRIVATE:
            raise PermissionDenied('Private chats cannot gain new members.')

        if user.pk == requester.pk:               # joining yourself
            if not chat.is_public:
                raise PermissionDenied('This chat is not public.')
        elif not can_manage_chat(chat, requester):  # adding someone else
            raise PermissionDenied('Only admins can add members.')

        member, created = ChatMember.all_objects.get_or_create(chat=chat, user=user)

        if not created:
            if not member.is_deleted and member.left_at is None:
                return member, False

            member.is_deleted = False
            member.left_at = None
            member.joined_at = timezone.now()
            member.save(update_fields=['is_deleted', 'left_at', 'joined_at'])

        # Notifying members about the new chat in their browser without needing to refresh
        chat_id = member.chat.id
        chat_type = member.chat.type
        payload = {
            'type': 'chat_list_update',
            'event': 'member_added',
            'chat_id': chat_id,
            'chat_type': chat_type,
            'user_id': user.id,
        }
        # The person who was added
        transaction.on_commit(lambda: notify_user(user.pk, payload))

        # Other members refresh member counts / info panel
        other_ids = list(
            ChatMember.objects.filter(
                chat_id=chat_id,
                is_deleted=False,
                left_at__isnull=True,
            )
            .exclude(user_id=user.pk)
            .values_list('user_id', flat=True)
        )
        transaction.on_commit(lambda: notify_users(other_ids, payload))

        logger.info('User with id of %s was added to chat with id of %s', user.id, chat_id)

        return member, True

    @staticmethod
    @transaction.atomic
    def delete(member, requester):
        chat = member.chat
        is_self = member.user_id == requester.pk

        # you can remove yourself (leave); otherwise you need to manage the chat
        if not is_self and not can_manage_chat(chat, requester):
            raise PermissionDenied('You do not have permission to remove this member.')

        if member.is_deleted or member.left_at is not None:
            raise ValidationError('User is not an active member.')

        if chat.owner_id == member.user_id:
            raise ValidationError('Owner cannot be removed from the chat.')

        if hasattr(member, 'admin'):
            member.admin.is_deleted = True
            member.admin.save(update_fields=['is_deleted'])

        member.is_deleted = True
        member.left_at = timezone.now()
        member.save(update_fields=['is_deleted', 'left_at'])

        # Notifying remove
        chat_id = chat.id
        user_id = member.user_id
        payload = {
            'type': 'chat_list_update',
            'event': 'member_removed',
            'chat_id': chat_id,
            'user_id': user_id,
        }
        transaction.on_commit(lambda: notify_user(user_id, payload))

        logger.info('Member with id of %s was removed from chat with id of %s', member.id, chat_id)

        return member