from ..models.chat import Chat


class PrivateChatSelector:
    @staticmethod
    def get_existing_chat(user, other_user):
        return (
            Chat.objects
            .filter(
                type=Chat.ChatType.PRIVATE,
                is_deleted=False,
                members__user=user,
                members__is_deleted=False,
                members__left_at__isnull=True,
            )
            .filter(
                members__user=other_user,
                members__is_deleted=False,
                members__left_at__isnull=True,
            )
            .distinct()
            .first()
        )
