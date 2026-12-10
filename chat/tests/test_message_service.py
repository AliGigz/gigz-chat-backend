from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from chat.models.chat import Chat
from chat.services.message_service import MessageService


pytestmark = pytest.mark.django_db

def test_member_can_send_and_text_is_stripped(make_chat, alice):
    msg = MessageService.create(make_chat(alice), alice, {"text": "  hi  "})
    assert msg.text == "hi"
    assert msg.sent is True

def test_non_member_cannot_send(make_chat, alice, bob):
    with pytest.raises(PermissionDenied):
        MessageService.create(make_chat(alice), bob, {"text": "hi"})

def test_only_admins_can_post_in_channels(make_chat, alice, bob):
    channel = make_chat(alice, type=Chat.ChatType.CHANNEL, members=[bob])
    with pytest.raises(PermissionDenied):
        MessageService.create(channel, bob, {"text": "hi"})
    assert MessageService.create(channel, alice, {"text": "hi"})  # owner is fine

def test_empty_message_is_rejected(make_chat, alice):
    with pytest.raises(ValidationError):
        MessageService.create(make_chat(alice), alice, {"text": "   "})

def test_scheduled_message_is_held_and_enqueued(
    make_chat, alice, scheduled_task, django_capture_on_commit_callbacks
):
    when = timezone.now() + timedelta(hours=1)
    with django_capture_on_commit_callbacks(execute=True):
        msg = MessageService.create(make_chat(alice), alice, {"text": "later", "scheduled_at": when})
    assert msg.sent is False
    scheduled_task.assert_called_once_with(args=[msg.pk], eta=when)

def test_only_sender_can_edit(make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    msg = MessageService.create(chat, alice, {"text": "v1"})
    with pytest.raises(PermissionDenied):
        MessageService.update(bob, msg, "hacked")
    MessageService.update(alice, msg, "v2")
    assert msg.text == "v2" and msg.is_edited
    assert msg.text_contents.count() == 2  # history is kept
