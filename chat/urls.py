from django.urls import path
from .views.search import SearchView
from .views.chat import ChatViewSet
from .views.message import MessageViewSet
from .views.member import MemberViewSet
from .views.admin import AdminViewSet


urlpatterns = [
    # Chats
    path('chats/', ChatViewSet.as_view({'get': 'list'}), name='chat-list'),
    path('chats/public/', ChatViewSet.as_view({'get': 'get_public'}), name='chat-public-list'),
    path('chats/<int:pk>/', ChatViewSet.as_view({'get': 'retrieve'}), name='chat-get'),
    path('chats/<int:pk>/update/', ChatViewSet.as_view({'patch': 'partial_update'}), name='chat-update'),
    path('chats/<int:pk>/delete/', ChatViewSet.as_view({'delete': 'destroy'}), name='chat-delete'),
    path('chats/create-private/', ChatViewSet.as_view({'post': 'create_private'}), name='chat-create-private'),
    path('chats/create/', ChatViewSet.as_view({'post': 'create'}), name='chat-create'),
    path('chats/<int:pk>/add-profile/', ChatViewSet.as_view({'post': 'add_profile'}), name='chat-add-profile'),
    path('chats/<int:pk>/delete-profile/', ChatViewSet.as_view({'delete': 'delete_profile'}), name='chat-delete-profile',),
    path('chats/<int:chat_id>/messages/', MessageViewSet.as_view({'get': 'list'}), name='chat-messages-list'),

    # Messages
    path('messages/create/', MessageViewSet.as_view({'post': 'create'}), name='message-create'),
    path('messages/<int:pk>/update/', MessageViewSet.as_view({'patch': 'partial_update'}), name='message-update'),
    path('messages/<int:pk>/delete/', MessageViewSet.as_view({'delete': 'destroy'}), name='message-delete'),
    path('messages/media/<int:media_pk>/', MessageViewSet.as_view({'delete': 'delete_media'}), name='message-delete-media',),
    path('messages/<int:pk>/mark-seen/', MessageViewSet.as_view({'post': 'mark_as_seen'}), name='message-mark-seen'),

    # Members
    path('members/create/', MemberViewSet.as_view({'post': 'create'}), name='member-create'),
    path('members/<int:pk>/delete/',MemberViewSet.as_view({'delete': 'destroy'}), name='member-delete'),
    path('members/add/', MemberViewSet.as_view({'post': 'add_member'}), name='member-add'),

    # Admin
    path('admins/create/', AdminViewSet.as_view({'post': 'create'}), name='admin-create'),
    path('admins/<int:pk>/delete/', AdminViewSet.as_view({'delete': 'destroy'}), name='admin-delete'),
    path('admins/add/', AdminViewSet.as_view({'post': 'add_admin'}), name='admin-add'),
    path('admins/remove/', AdminViewSet.as_view({'post': 'remove_admin'}), name='admin-remove'),

    # Search
    path('search/', SearchView.as_view(), name='search'),
]
