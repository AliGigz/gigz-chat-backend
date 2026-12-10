from ..models.chat import Chat


class ChatSelector:
    @staticmethod
    def get_user_chats(user):
        return (
            Chat.objects
            .filter(
                is_deleted=False,
                members__user=user,
                members__is_deleted=False,
                members__left_at__isnull=True,
            )
            .distinct()
            .prefetch_related(
                'members__user',
                'profile_images',
            )
            .order_by('-date_updated', '-id')
        )

    @staticmethod
    def get_public_chats():
        return (
            Chat.objects
            .filter(
                is_deleted=False,
                is_public=True,
            )
            .distinct()
            .prefetch_related(
                'members__user',
                'profile_images',
            )
            .order_by('-date_updated', '-id')
        )
