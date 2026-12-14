from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status
from ..selectors.message_selectors import MessageSelector
from ..pagination import MessagePagination
from ..services.message_service import MessageService
from ..serializers.message import MessageSerializer
from ..models.message import MediaContent
from ..models.message import Message


class MessageViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = MessageSerializer
    parser_classes = [MultiPartParser, FormParser]
    pagination_class = MessagePagination

    def get_queryset(self):
        chat_id = self.kwargs.get('chat_id')
        user = self.request.user

        # List: /chats/<chat_id>/messages/
        if chat_id is not None:
            queryset = MessageSelector.get_chat_messages(chat_id=chat_id, user=user)
        else:
            # Update / delete: /messages/<pk>/... (no chat_id in URL)
            queryset = MessageSelector.get_user_accessible_messages(user)

        # Defensive: ensure we always return a QuerySet, not a list.
        # CursorPagination calls .order_by() which lists don't have.
        if not hasattr(queryset, 'order_by'):
            import logging
            logger = logging.getLogger(__name__)
            logger.error(
                'MessageViewSet.get_queryset returned %s instead of QuerySet. '
                'chat_id=%s user=%s',
                type(queryset).__name__, chat_id, user.pk if user else None,
            )
            return Message.objects.none()

        return queryset

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        message = MessageService.create(
            chat=serializer.validated_data.get('chat'),
            user=request.user,
            data=serializer.validated_data,
        )

        message_data = self.get_serializer(message).data

        if message.sent:
            channel_layer = get_channel_layer()

            transaction.on_commit(
                lambda: async_to_sync(channel_layer.group_send)(
                    f'chat_{message.chat_id}',
                    {
                        'type': 'chat.message',
                        'data': message_data,
                    },
                )
            )

        return Response(message_data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        message = self.get_object()
        serializer = self.get_serializer(message, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        updated_message = MessageService.update(
            request.user, message, serializer.validated_data.get('text')
        )
        updated_message_data = self.get_serializer(updated_message).data

        channel_layer = get_channel_layer()

        transaction.on_commit(
            lambda: async_to_sync(channel_layer.group_send)(
                f'chat_{updated_message.chat_id}',
                {
                    'type': 'chat.message.updated',
                    'data': updated_message_data,
                },
            )
        )

        return Response(updated_message_data, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        message = self.get_object()
        MessageService.delete(request.user, message)
        channel_layer = get_channel_layer()

        transaction.on_commit(
            lambda: async_to_sync(channel_layer.group_send)(
                f'chat_{message.chat_id}',
                {
                    'type': 'chat.message.deleted',
                    'message_id': message.id,
                },
            )
        )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['DELETE'], url_path=r'media/(?P<media_pk>[^/.]+)')
    def delete_media(self, request, media_pk):
        media = get_object_or_404(MediaContent, pk=media_pk)
        message = MessageService.delete_media_contents(request.user, media)

        updated_message_data = self.get_serializer(message).data
        channel_layer = get_channel_layer()

        transaction.on_commit(
            lambda: async_to_sync(channel_layer.group_send)(
                f'chat_{message.chat_id}',
                {
                    'type': 'chat.message.updated',
                    'data': updated_message_data,
                },
            )
        )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['POST'])
    def mark_as_seen(self, request, pk=None):
        message = get_object_or_404(Message, pk=pk)
        message = MessageService.mark_as_seen(request.user, message)

        updated_message_data = self.get_serializer(message).data
        channel_layer = get_channel_layer()

        transaction.on_commit(
            lambda: async_to_sync(channel_layer.group_send)(
                f'chat_{message.chat_id}',
                {
                    'type': 'message.seen',
                    'message_ids': [message.id],
                    'user_id': request.user.id,
                },
            )
        )

        return Response(updated_message_data, status=status.HTTP_200_OK)
