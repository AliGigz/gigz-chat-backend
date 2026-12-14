from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework.exceptions import PermissionDenied
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from users.models import CustomUser
from ..selectors.chat_selectors import ChatSelector
from ..pagination import ChatPagination
from ..services.private_chat_service import PrivateChatService
from ..serializers.chat import ChatSerializer, ChatProfileImageSerializer
from ..services.chat_service import ChatService
from ..services.chat_profile_image_service import ChatProfileImageService
from ..models.chat import ChatProfileImage
from ..permissions.chat import check_chat_management_permission
from ..selectors.member_selector import MemberSelector
from ..utils.notification import notify_users


class ChatViewSet(ModelViewSet):
    serializer_class = ChatSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = ChatPagination

    def get_queryset(self):
        return ChatSelector.get_user_chats(self.request.user)

    @method_decorator(cache_page(60 * 5))
    def get_public(self, request, *args, **kwargs):
        chats = ChatSelector.get_public_chats()
        page = self.paginate_queryset(chats)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def destroy(self, request, *args, **kwargs):
        chat = self.get_object()
        ChatService.delete(chat, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        chat = ChatService.create(user=request.user, data=serializer.validated_data)

        return Response(self.get_serializer(chat).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['POST'])
    def create_private(self, request):
        other_user = get_object_or_404(CustomUser, pk=request.data.get('user_id'))
        chat, created = PrivateChatService.create(user=request.user, other_user=other_user)

        serializer = self.get_serializer(chat)

        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['POST'])
    def add_profile(self, request, *args, **kwargs):
        chat = self.get_object()
        if chat.owner != request.user:
            raise PermissionDenied('Only the chat owner can change the chat profile.')

        serializer = ChatProfileImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile = ChatProfileImageService.create(chat=chat, image=serializer.validated_data['image'])

        return Response(ChatProfileImageSerializer(profile).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['DELETE'])
    def delete_profile(self, request, *args, **kwargs):
        chat = self.get_object()
        profile = get_object_or_404(ChatProfileImage, pk=request.data.get('image_pk'), chat=chat)

        if chat.owner != request.user:
            raise PermissionDenied('Only the chat owner can delete the chat profile.')

        ChatProfileImageService.delete(profile)

        return Response(status=status.HTTP_204_NO_CONTENT)
        

    def partial_update(self, request, *args, **kwargs):
        chat = self.get_object()
        check_chat_management_permission(chat, request.user)

        data = request.data.copy()
        data.pop('type', None)

        serializer = self.get_serializer(chat, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        payload = {
            'type': 'chat_list_update',
            'event': 'chat_updated',
            'chat_id': chat.pk,
        }
        transaction.on_commit(lambda: notify_users(MemberSelector.active_member_ids(chat), payload))

        return Response(serializer.data)
