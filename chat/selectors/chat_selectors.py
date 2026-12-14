from ..models.chat import Chat
from ..utils.cache import get_cached, set_cached


class ChatSelector:
    @staticmethod
    def get_user_chats(user):
        cache_key = f"gigz:chat:list:user:{user.id}"
        cached_pks = get_cached(cache_key)

        base_qs = (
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
        )

        if cached_pks is not None:
            return base_qs.filter(pk__in=cached_pks).order_by('-date_updated', '-id')

        qs = base_qs.order_by('-date_updated', '-id')
        pks = list(qs.values_list('pk', flat=True))
        set_cached(cache_key, pks)
        return qs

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
