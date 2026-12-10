from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
import redis


def _redis():
    host = getattr(settings, 'REDIS_HOST', None) or '127.0.0.1'
    port = int(getattr(settings, 'REDIS_PORT', None) or 6379)
    try:
        hosts = settings.CHANNEL_LAYERS['default']['CONFIG']['hosts'][0]
        if isinstance(hosts, (list, tuple)):
            host, port = hosts[0], int(hosts[1])
        elif isinstance(hosts, str) and hosts.startswith('redis://'):
            from urllib.parse import urlparse
            u = urlparse(hosts)
            host = u.hostname or host
            port = u.port or port
    except Exception:
        pass
    return redis.Redis(host=host, port=port, db=2, decode_responses=True)

def _key(chat_id):
    return f'chat:{chat_id}:presence'

def user_connected(chat_id, user_id):
    r = _redis()
    key = _key(chat_id)
    count = r.hincrby(key, str(user_id), 1)
    r.expire(key, 60 * 60 * 24)
    return int(count) == 1  # newly online

def user_disconnected(chat_id, user_id):
    r = _redis()
    key = _key(chat_id)
    count = r.hincrby(key, str(user_id), -1)
    if count <= 0:
        r.hdel(key, str(user_id))
        return True  # now offline
    return False

def online_count(chat_id):
    return int(_redis().hlen(_key(chat_id)))

def online_user_ids(chat_id):
    return [int(uid) for uid in _redis().hkeys(_key(chat_id))]

def broadcast_presence(chat_id):
    layer = get_channel_layer()
    if not layer:
        return
    payload = {
        'type': 'presence',
        'chat_id': int(chat_id),
        'online_count': online_count(chat_id),
        'online_user_ids': online_user_ids(chat_id),
    }
    async_to_sync(layer.group_send)(
        f'chat_{chat_id}',
        {'type': 'chat.presence', 'data': payload},
    )
