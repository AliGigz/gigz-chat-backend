from ..models.message import Message


class MessageSelector:
    @staticmethod
    def get_chat_messages(chat_id, user):
        return (
            Message.objects
            .filter(
                chat_id=chat_id,
                chat__members__user=user,
                chat__members__is_deleted=False,
                chat__members__left_at__isnull=True,
                chat__is_deleted=False,
                is_deleted=False,
                sent=True,
            )
            .select_related('chat', 'sender')
            .prefetch_related(
                'text_contents',
                'media_contents',
            )
            .order_by('-date_created', '-id')
            .distinct()
        )

    @staticmethod
    def get_user_accessible_messages(user):
        """Messages in chats the user is an active member of (for update/delete by pk)."""
        return (
            Message.objects
            .filter(
                is_deleted=False,
                chat__is_deleted=False,
                chat__members__user=user,
                chat__members__is_deleted=False,
                chat__members__left_at__isnull=True,
            )
            .select_related('chat', 'sender')
            .prefetch_related(
                'text_contents',
                'media_contents',
            )
            .distinct()
        )

    @staticmethod
    def get_none():
        return Message.objects.none()
