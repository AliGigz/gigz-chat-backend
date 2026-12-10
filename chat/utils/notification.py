from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def notify_user(user_id, payload: dict) -> None:
    if user_id is None:
        return
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        f'user_{user_id}',
        {
            'type': 'user.event',  # → method user_event on the consumer
            'data': payload,
        },
    )

def notify_users(user_ids, payload: dict) -> None:
    seen = set()
    for uid in user_ids:
        if uid is None or uid in seen:
            continue
        seen.add(uid)
        notify_user(uid, payload)
