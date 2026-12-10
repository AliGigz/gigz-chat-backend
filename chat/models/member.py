from django.db import models
from users.base import SoftDeleteModel
from users.models import CustomUser
from .chat import Chat

class ChatMember(SoftDeleteModel):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='chat_participations')
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['chat', 'user'], name='unique_chat_participant')
        ]

class ChatAdmin(SoftDeleteModel):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        OWNER = 'owner', 'Owner'

    member = models.OneToOneField(ChatMember, on_delete=models.CASCADE, related_name='admin')
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.ADMIN)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (f'ChatAdmin(participant_id={self.member_id}, role={self.role}, is_deleted={self.is_deleted})')

