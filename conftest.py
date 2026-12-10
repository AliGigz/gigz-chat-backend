from unittest.mock import patch
import pytest
from rest_framework.test import APIClient
from users.models import CustomUser
from chat.models.chat import Chat
from chat.models.member import ChatMember
from chat.services.chat_service import ChatService
from chat.tasks.message_tasks import send_scheduled_message
from channels.db import database_sync_to_async


@pytest.fixture(autouse=True)
def scheduled_task():
    """Never talk to the Celery broker. Tests can assert on the mock."""
    with patch.object(send_scheduled_message, "apply_async") as mock:
        yield mock

@pytest.fixture(autouse=True)
def media_tmp(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path  # uploaded files don't pollute your repo

@pytest.fixture
def make_user(db):
    def _make(username, password="pass12345-x"):
        return CustomUser.objects.create_user(username=username, password=password)
    return _make

@pytest.fixture
def alice(make_user): return make_user("alice")
@pytest.fixture
def bob(make_user): return make_user("bob")
@pytest.fixture
def carol(make_user): return make_user("carol")

@pytest.fixture
def client_for():
    def _client(user):
        c = APIClient()
        c.force_authenticate(user)  # skips JWT, so view tests stay focused
        return c
    return _client

@pytest.fixture
def make_chat(db):
    def _make(owner, type=Chat.ChatType.GROUP, members=(), **extra):
        chat = ChatService.create(owner, {"type": type, "name": "Test", **extra})
        for user in members:
            ChatMember.objects.create(chat=chat, user=user)
        return chat
    return _make

@pytest.fixture(autouse=True)
def fresh_channel_layer():
    """New in-memory layer per test, so groups/queues can't leak between tests."""
    from channels.layers import channel_layers
    channel_layers.backends = {}
    yield

@pytest.fixture
def amake_chat(make_chat):
    return database_sync_to_async(make_chat)
