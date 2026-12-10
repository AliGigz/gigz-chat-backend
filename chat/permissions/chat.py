from rest_framework.exceptions import PermissionDenied
from ..models.chat import Chat
from ..models.member import ChatAdmin


def can_manage_chat(chat, user):
    if chat.owner_id == user.pk:
        return True

    return ChatAdmin.objects.filter(
        member__chat=chat,
        member__user=user,
        member__is_deleted=False,
        member__left_at__isnull=True,
        role__in=[
            ChatAdmin.Role.ADMIN,
            ChatAdmin.Role.OWNER,
        ],
    ).exists()


def check_chat_management_permission(chat, user):
    if not can_manage_chat(chat, user):
        raise PermissionDenied('You do not have permission to manage this chat.')

def can_post_in_chat(chat, user):
    if chat.type != Chat.ChatType.CHANNEL:
        return True
    return can_manage_chat(chat, user)
    
def check_chat_management_permission(chat, user):
    if not can_manage_chat(chat, user):
        raise PermissionDenied('You do not have permission to manage this chat.')

def check_channel_post_permission(chat, user):
    if not can_post_in_chat(chat, user):
        raise PermissionDenied('You are not allowed to post in this chat.')
