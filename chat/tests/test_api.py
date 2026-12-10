import asyncio
import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.urls import reverse
from rest_framework.test import APIClient
from ..models.member import ChatMember
from ..services.private_chat_service import PrivateChatService


pytestmark = pytest.mark.django_db

async def _receive(layer, channel):
    return await asyncio.wait_for(layer.receive(channel), timeout=1)  # fail, don't hang

def test_creating_a_message_broadcasts_to_the_chat_group(
    client_for, make_chat, alice, django_capture_on_commit_callbacks
):
    chat = make_chat(alice)
    layer = get_channel_layer()
    channel = async_to_sync(layer.new_channel)()
    async_to_sync(layer.group_add)(f"chat_{chat.id}", channel)

    with django_capture_on_commit_callbacks(execute=True):
        res = client_for(alice).post(
            reverse("message-create"), {"chat_id": chat.id, "text": "hello"}, format="multipart"
        )

    assert res.status_code == 201
    event = async_to_sync(_receive)(layer, channel)
    assert event["type"] == "chat.message"
    assert event["data"]["text"] == "hello"

def test_empty_message_returns_400(client_for, make_chat, alice):
    chat = make_chat(alice)
    res = client_for(alice).post(reverse("message-create"), {"chat_id": chat.id}, format="multipart")
    assert res.status_code == 400

def test_jwt_flow(make_user):
    make_user("dave", "pass12345-x")
    res = APIClient().post(reverse("token_obtain_pair"), {"username": "dave", "password": "pass12345-x"}, format="json")
    assert res.status_code == 200
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    assert c.get(reverse("chat-list")).status_code == 200


def test_non_admin_cannot_add_members(client_for, make_chat, alice, bob, carol):
    chat = make_chat(alice, members=[bob])
    res = client_for(bob).post(reverse("member-add"), {"chat": chat.id, "user": carol.id}, format="json")
    assert res.status_code == 403

def test_stranger_cannot_join_a_private_chat(client_for, alice, bob, carol):
    chat, _ = PrivateChatService.create(alice, bob)
    res = client_for(carol).post(reverse("member-create"), {"chat": chat.id}, format="json")
    assert res.status_code == 403

def test_member_cannot_promote_themselves(client_for, make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    member = ChatMember.objects.get(chat=chat, user=bob)
    res = client_for(bob).post(reverse("admin-create"), {"member": member.id}, format="json")
    assert res.status_code == 403

def test_admin_can_add_member(client_for, make_chat, alice, carol):
    chat = make_chat(alice)
    res = client_for(alice).post(reverse("member-add"), {"chat": chat.id, "user": carol.id}, format="json")
    assert res.status_code == 201

def test_user_can_join_public_chat(client_for, make_chat, alice, bob):
    chat = make_chat(alice, is_public=True)
    res = client_for(bob).post(reverse("member-create"), {"chat": chat.id}, format="json")
    assert res.status_code == 201

def test_member_can_leave(client_for, make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    m = ChatMember.objects.get(chat=chat, user=bob)
    assert client_for(bob).delete(reverse("member-delete", args=[m.id])).status_code == 204

def test_member_cannot_remove_others(client_for, make_chat, alice, bob, carol):
    chat = make_chat(alice, members=[bob, carol])
    m = ChatMember.objects.get(chat=chat, user=carol)
    assert client_for(bob).delete(reverse("member-delete", args=[m.id])).status_code == 403

def test_owner_can_promote_and_demote(client_for, make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    m = ChatMember.objects.get(chat=chat, user=bob)
    res = client_for(alice).post(reverse("admin-create"), {"member": m.id}, format="json")
    assert res.status_code == 201
    res = client_for(alice).delete(reverse("admin-delete", args=[res.data["id"]]))
    assert res.status_code == 204

def test_deleted_user_cannot_log_in(client_for, make_user):
    user = make_user("erin", "pass12345-x")
    client_for(user).delete(reverse("delete-user"))
    res = APIClient().post(reverse("token_obtain_pair"),
                           {"username": "erin", "password": "pass12345-x"}, format="json")
    assert res.status_code == 401

def test_member_cannot_edit_chat(client_for, make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    res = client_for(bob).patch(reverse("chat-update", args=[chat.id]), {"name": "hacked"}, format="json")
    assert res.status_code == 403

def test_owner_can_rename_but_not_change_type(client_for, make_chat, alice):
    chat = make_chat(alice)
    res = client_for(alice).patch(reverse("chat-update", args=[chat.id]),
                                  {"name": "New", "type": "channel"}, format="json")
    assert res.status_code == 200
    chat.refresh_from_db()
    assert chat.name == "New" and chat.type == "group"
