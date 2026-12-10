from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from chat.models.member import ChatMember
from chat.selectors.chat_selectors import ChatSelector
from chat.selectors.member_selector import MemberSelector
from chat.selectors.message_selectors import MessageSelector
from chat.services.chat_service import ChatService
from chat.services.member_service import MemberService
from chat.services.message_service import MessageService
from chat.services.private_chat_service import PrivateChatService


pytestmark = pytest.mark.django_db

def test_member_is_inactive_after_leaving(make_chat, alice, bob):
    chat = make_chat(alice, members=[bob])
    assert MemberSelector.is_active_member(chat.id, bob)
    MemberService.delete(ChatMember.objects.get(chat=chat, user=bob), alice)
    assert not MemberSelector.is_active_member(chat.id, bob)

def test_nobody_is_a_member_of_a_deleted_chat(make_chat, alice):
    chat = make_chat(alice)
    ChatService.delete(chat, alice)
    assert not MemberSelector.is_active_member(chat.id, alice)

def test_user_chats_and_public_chats(make_chat, alice, bob):
    mine = make_chat(alice)
    public = make_chat(bob, is_public=True)
    assert list(ChatSelector.get_user_chats(alice)) == [mine]
    assert public in ChatSelector.get_public_chats()
    assert mine not in ChatSelector.get_public_chats()

def test_private_chat_is_reused_in_both_directions(alice, bob):
    chat, created = PrivateChatService.create(alice, bob)
    again, created_again = PrivateChatService.create(bob, alice)
    assert created and not created_again and again.pk == chat.pk

def test_cannot_dm_yourself(alice):
    with pytest.raises(ValidationError):
        PrivateChatService.create(alice, alice)

def test_message_list_hides_scheduled_deleted_and_non_member(make_chat, alice, bob, carol):
    chat = make_chat(alice, members=[bob])
    visible = MessageService.create(chat, alice, {"text": "hi"})
    MessageService.create(chat, alice, {"text": "later", "scheduled_at": timezone.now() + timedelta(hours=1)})
    gone = MessageService.create(chat, alice, {"text": "gone"})
    MessageService.delete(alice, gone)

    assert [m.id for m in MessageSelector.get_chat_messages(chat.id, bob)] == [visible.id]
    assert not MessageSelector.get_chat_messages(chat.id, carol).exists()
