from ..models.member import ChatMember


class MemberSelector:
    @staticmethod
    def get_members():
        return ChatMember.objects.all()

    @staticmethod
    def is_active_member(chat_id, user):
        return ChatMember.objects.filter(
            chat_id=chat_id,
            user=user,
            is_deleted=False,
            left_at__isnull=True,
            chat__is_deleted=False,
        ).exists()

    @staticmethod
    def active_member_ids(chat):
        return list(
            chat.members.filter(
                is_deleted=False,
                left_at__isnull=True,
            ).values_list('user_id', flat=True)
        )
    @staticmethod
    def active_chat_ids(user):
        return list(
            ChatMember.objects.filter(
                user=user,
                is_deleted=False,
                left_at__isnull=True,
                chat__is_deleted=False,
            ).values_list('chat_id', flat=True)
        )