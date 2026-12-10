from logging import getLogger
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async, sync_to_async
from ..selectors.member_selector import MemberSelector
from . import presence


logger = getLogger(__name__)

class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.chat_id = self.scope['url_route']['kwargs']['chat_id']
        self.user = self.scope['user']

        if not self.user.is_authenticated:
            logger.warning('Unauthorized WebSocket connection attempt for chat %s', self.chat_id)
            await self.close(code=4401)
            return

        if not await self.is_active_member():
            logger.warning('User %s attempted to connect to chat %s without active membership', self.user.pk, self.chat_id)
            await self.close(code=4403)
            return

        self.group_name = f'chat_{self.chat_id}'

        await self.channel_layer.group_add(self.group_name, self.channel_name)

        await self.accept()

        await sync_to_async(presence.user_connected)(self.chat_id, self.user.pk)
        self._presence_tracked = True
        await sync_to_async(presence.broadcast_presence)(self.chat_id)

        count = await sync_to_async(presence.online_count)(self.chat_id)
        ids = await sync_to_async(presence.online_user_ids)(self.chat_id)
        await self.send_json({
            'type': 'presence',
            'chat_id': int(self.chat_id),
            'online_count': count,
            'online_user_ids': ids,
        })

        logger.info('User %s connected to chat %s', self.user.pk, self.chat_id)

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

            logger.info('User %s disconnected from chat %s (code: %s)', self.user.pk, self.chat_id, close_code)

        if getattr(self, '_presence_tracked', False):
            try:
                await sync_to_async(presence.user_disconnected)(self.chat_id, self.user.pk)
                await sync_to_async(presence.broadcast_presence)(self.chat_id)
            except Exception:
                logger.exception('Failed to update presence on disconnect')

    async def chat_presence(self, event):
        await self.send_json(event['data'])

    async def chat_message(self, event):
        if not await self.is_active_member():
            logger.warning(
                'User %s is no longer an active member of chat %s',
                self.user.pk,
                self.chat_id
            )
            await self.close(code=4403)
            return

        await self.send_json(event['data'])

    async def chat_message_updated(self, event):
        if not await self.is_active_member():
            await self.close(code=4403)
            return

        await self.send_json({
            'type': 'message_updated',
            'data': event['data'],
        })

    async def chat_message_deleted(self, event):
        if not await self.is_active_member():
            await self.close(code=4403)
            return

        await self.send_json({
            'type': 'message_deleted',
            'message_id': event['message_id'],
        })

    async def message_seen(self, event):
        await self.send_json({
            'type': 'message.seen',
            'message_ids': event['message_ids'],
            'user_id': event['user_id']
        })

    @database_sync_to_async
    def is_active_member(self):
        return MemberSelector.is_active_member(chat_id=self.chat_id, user=self.user)
