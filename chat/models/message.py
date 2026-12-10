from django.db import models
from users.models import CustomUser
from users.base import SoftDeleteModel
from ..utils.path import generate_message_files_path
from .chat import Chat

class Message(SoftDeleteModel):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(CustomUser, on_delete=models.PROTECT, related_name='sent_messages')
    reply_to = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replies',)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent = models.BooleanField(default=True)
    is_seen = models.BooleanField(default=False)
    is_edited = models.BooleanField(default=False)

    class Meta:
        ordering = ['date_created']
        indexes = [models.Index(fields=['chat', 'date_created']),]

    def __str__(self):
        return f'Message(id={self.pk}, chat_id={self.chat_id})'

    @property
    def text(self):
        result = self.text_contents.first()
        return result.text if result else ''

class TextContent(SoftDeleteModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='text_contents')
    text = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_created', '-pk']

class MediaContent(SoftDeleteModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='media_contents')
    image = models.ImageField(upload_to=generate_message_files_path, null=True, blank=True)
    video = models.FileField(upload_to=generate_message_files_path, null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_created', '-pk']
