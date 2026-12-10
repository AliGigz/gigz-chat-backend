import pytest
import json
from channels.db import database_sync_to_async
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.conf import settings
from django.test import override_settings
from rest_framework_simplejwt.tokens import AccessToken
from backend.asgi import application   # full stack: JWT middleware + routing
from chat.models.member import ChatMember
from chat.services.member_service import MemberService

pytestmark = pytest.mark.django_db(transaction=True)


def ws(path, user=None, token=None):
    token = token or (str(AccessToken.for_user(user)) if user else None)
    qs = f"?token={token}" if token else ""
    return WebsocketCommunicator(
        application,
        f"{path}{qs}",
        headers=[(b"origin", settings.CORS_ALLOWED_ORIGINS[0].encode())],
    )

async def receive_non_presence(comm):
    while True:
        msg = await comm.receive_json_from()
        if msg.get("type") != "presence":
            return msg

async def receive_until_close(comm):
    while True:
        out = await comm.receive_output()
        if out["type"] == "websocket.close":
            return out
        assert json.loads(out["text"]).get("type") == "presence"
    
@database_sync_to_async
def remove_member(chat, user, actor):
    MemberService.delete(ChatMember.objects.get(chat=chat, user=user), actor)


@database_sync_to_async
def add_member(chat, user, actor):
    MemberService.create(user.id, chat.id, actor)


async def test_anonymous_is_rejected(amake_chat, alice):
    chat = await amake_chat(alice)
    connected, code = await ws(f"/ws/chat/{chat.id}/").connect()
    assert (connected, code) == (False, 4401)


async def test_garbage_token_is_rejected(amake_chat, alice):
    chat = await amake_chat(alice)
    connected, code = await ws(f"/ws/chat/{chat.id}/", token="not-a-jwt").connect()
    assert (connected, code) == (False, 4401)


async def test_non_member_is_rejected(amake_chat, alice, bob):
    chat = await amake_chat(alice)
    connected, code = await ws(f"/ws/chat/{chat.id}/", bob).connect()
    assert (connected, code) == (False, 4403)

async def test_member_receives_group_messages(amake_chat, alice):
    chat = await amake_chat(alice)
    comm = ws(f"/ws/chat/{chat.id}/", alice)

    connected, _ = await comm.connect()
    assert connected

    await get_channel_layer().group_send(
        f"chat_{chat.id}",
        {
            "type": "chat.message",
            "data": {"text": "hi"},
        },
    )

    assert await receive_non_presence(comm) == {"text": "hi"}

    await comm.disconnect()

async def test_removed_member_is_cut_off_on_next_broadcast(amake_chat, alice, bob):
    chat = await amake_chat(alice, members=[bob])
    comm = ws(f"/ws/chat/{chat.id}/", bob)

    connected, _ = await comm.connect()
    assert connected

    await remove_member(chat, bob, alice)

    await get_channel_layer().group_send(
        f"chat_{chat.id}",
        {
            "type": "chat.message",
            "data": {"text": "secret"},
        },
    )

    out = await receive_until_close(comm)

    assert out["code"] == 4403

    await comm.disconnect()

# --- user socket -----------------------------------------------------------

async def test_user_socket_rejects_anonymous():
    connected, code = await ws("/ws/user/").connect()
    assert (connected, code) == (False, 4401)


async def test_user_socket_gets_notified_when_added_to_a_chat(amake_chat, alice, bob):
    chat = await amake_chat(alice)
    comm = ws("/ws/user/", bob)
    connected, _ = await comm.connect()
    assert connected

    await add_member(chat, bob, alice)

    event = await comm.receive_json_from()
    assert event["event"] == "member_added" and event["chat_id"] == chat.id
    await comm.disconnect()

@pytest.mark.asyncio
async def test_rejects_unknown_origin(alice):
    token = str(AccessToken.for_user(alice))
    comm = WebsocketCommunicator(
        application,
        f"/ws/user/?token={token}",
        headers=[(b"origin", b"http://evil.example")],
    )
    connected, _ = await comm.connect()
    assert connected is False

async def origin_connects(user, origin):
    token = str(AccessToken.for_user(user))
    headers = [(b"origin", origin.encode())] if origin else []
    comm = WebsocketCommunicator(
        application, f"/ws/user/?token={token}", headers=headers
    )
    connected, _ = await comm.connect()
    if connected:
        await comm.disconnect()
    return connected

async def test_allowed_origin_connects(alice, settings):
    assert await origin_connects(alice, settings.CORS_ALLOWED_ORIGINS[0])

async def test_unknown_origin_rejected(alice):
    assert not await origin_connects(alice, "http://evil.example")

async def test_missing_origin_allowed_when_enabled(alice, settings):
    settings.WS_ALLOW_MISSING_ORIGIN = True
    assert await origin_connects(alice, None)

async def test_missing_origin_rejected_when_strict(alice, settings):
    settings.WS_ALLOW_MISSING_ORIGIN = False
    assert not await origin_connects(alice, None)
    