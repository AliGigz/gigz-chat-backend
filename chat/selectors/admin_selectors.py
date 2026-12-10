from ..models.member import ChatAdmin


class AdminSelector:
    @staticmethod
    def get_admins():
        return ChatAdmin.objects.all()

    @staticmethod
    def is_active_admin(chat_id, user):
        return ChatAdmin.objects.filter(
            member__chat_id=chat_id,
            member__user=user,
            is_deleted=False,
            member__is_deleted=False,
            member__left_at__isnull=True,
            member__chat__is_deleted=False,
        ).exists()
