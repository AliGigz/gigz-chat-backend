from logging import getLogger
from django.db import transaction
from rest_framework.exceptions import ValidationError
from ..utils.notification import notify_users
from ..models.chat import Chat, ChatProfileImage
from ..utils.image import resize_image
from ..selectors.member_selector import MemberSelector


logger = getLogger(__name__)

class ChatProfileImageService:
    @staticmethod
    @transaction.atomic
    def create(chat, image):
        if chat.type == Chat.ChatType.PRIVATE:
            raise ValidationError('Private chats cannot have profile images.')

        image = resize_image(image)

        profile_image = ChatProfileImage.objects.create(chat=chat, image=image)

        logger.info('A new profile image was added to chat with id of %s', chat.id)        

        payload = {
            'type': 'chat_list_update',
            'event': 'chat_updated',
            'chat_id': chat.pk,
        }
        transaction.on_commit(lambda: notify_users(MemberSelector.active_member_ids(chat), payload))
        
        return profile_image

    @staticmethod
    @transaction.atomic
    def delete(profile):
        profile.is_deleted = True
        profile.save(update_fields=['is_deleted'])

        logger.info('Profile image with id of %s was deleted', profile.id)        

        payload = {
            'type': 'chat_list_update',
            'event': 'chat_updated',
            'chat_id': profile.chat.pk,
        }
        transaction.on_commit(lambda: notify_users(MemberSelector.active_member_ids(profile.chat), payload))

        return profile
