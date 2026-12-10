from logging import getLogger
from django.db import transaction
from rest_framework.exceptions import ValidationError, PermissionDenied
from ..models.member import ChatAdmin


logger = getLogger(__name__)

class AdminService:
    @staticmethod
    @transaction.atomic
    def create(member, user):
        if user != member.chat.owner:
            raise PermissionDenied("Only the owner of the chat can promote a member to admin.")

        admin = ChatAdmin.all_objects.filter(member_id=member.id).first()
        # Check if the user is admin
        if admin and not admin.is_deleted:
            raise ValidationError("This member is already an admin.")

        # Not creating another admin instance if the user was admin before and just make deleted false
        if admin and admin.is_deleted:
            admin.is_deleted = False
            admin.save(update_fields=['is_deleted'])
            return admin, False

        admin = ChatAdmin.objects.create(member=member, role=ChatAdmin.Role.ADMIN)

        logger.info('Member with id of %s was promoted to admin', member.id)

        return admin, True

    @staticmethod
    @transaction.atomic
    def delete(admin, actor):
        if admin.member.chat.owner_id != actor.pk:
            raise PermissionDenied("Only the owner can remove an admin.")

        # Can't remove owner of a chat from being an admin
        if admin.role == ChatAdmin.Role.OWNER:
            raise PermissionDenied("Cannot delete the owner of the chat.")

        admin.is_deleted = True
        admin.save(update_fields=['is_deleted'])

        logger.info('Admin with id of %s was deleted from being an admin', admin.id)

        return admin, True

    @staticmethod
    @transaction.atomic
    def delete_by_member(member, actor):
        admin = (
            ChatAdmin.all_objects
            .filter(member_id=member.id, is_deleted=False)
            .select_related('member', 'member__chat')
            .first()
        )

        if not admin:
            raise ValidationError("This member is not an admin.")
        return AdminService.delete(admin, actor)
