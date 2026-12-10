from django.db import models
from django.core.exceptions import ValidationError
from users.base import SoftDeleteModel
from users.models import CustomUser
from ..utils.path import generate_chat_profile_image_path

class Chat(SoftDeleteModel):
    class ChatType(models.TextChoices):
        PRIVATE = 'private', 'Private'
        GROUP = 'group', 'Group'
        CHANNEL = 'channel', 'Channel'

    owner = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_chats')
    type = models.CharField(max_length=20, choices=ChatType.choices)
    name = models.CharField(max_length=128, null=True, blank=True)
    bio = models.TextField(blank=True, null=True)
    is_public = models.BooleanField(default=False)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Chat(id={self.id}, type={self.type}, name={self.name}, date_created={self.date_created})'

class ChatProfileImage(SoftDeleteModel):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='profile_images')
    image = models.ImageField(upload_to=generate_chat_profile_image_path)
    date_created = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.chat and self.chat.type == Chat.ChatType.PRIVATE:
            raise ValidationError({'chat': 'Private chats cannot have profile images.'})
