from datetime import timedelta
import pytest
from django.utils import timezone
from chat.models.message import Message
from chat.services.message_service import MessageService
from chat.tasks.message_tasks import send_scheduled_message


pytestmark = pytest.mark.django_db

def _scheduled(chat, user):
    return MessageService.create(chat, user, {"text": "later", "scheduled_at": timezone.now() + timedelta(hours=1)})

def test_due_message_gets_sent(make_chat, alice, django_capture_on_commit_callbacks):
    msg = _scheduled(make_chat(alice), alice)
    Message.objects.filter(pk=msg.pk).update(scheduled_at=timezone.now() - timedelta(seconds=1))
    with django_capture_on_commit_callbacks(execute=True):
        send_scheduled_message(msg.pk)  # shared_task can be called directly
    msg.refresh_from_db()
    assert msg.sent

def test_not_yet_due_message_is_requeued(make_chat, alice, scheduled_task, django_capture_on_commit_callbacks):
    msg = _scheduled(make_chat(alice), alice)
    scheduled_task.reset_mock()
    with django_capture_on_commit_callbacks(execute=True):
        send_scheduled_message(msg.pk)
    msg.refresh_from_db()
    assert not msg.sent
    scheduled_task.assert_called_once()