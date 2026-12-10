from .client import get_es
from .indices import MESSAGES_INDEX
from .indices import MESSAGES_MAPPING


def message_to_doc(message):
    chat = message.chat
    return {
        'message_id': message.pk,
        'chat_id': message.chat_id,
        'chat_type': chat.type,
        'chat_name': chat.name or '',
        'sender_id': message.sender_id,
        'sender_username': getattr(message.sender, 'username', '') or '',
        'text': message.text or '',  # your @property from latest TextContent
        'date_created': message.date_created.isoformat() if message.date_created else None,
        'is_deleted': bool(message.is_deleted),
    }

def index_message(message):
    """Create or replace document. Call after commit."""
    if not message.sent:
        return  # skip scheduled-not-yet-sent if you want
    es = get_es()
    es.index(
        index=MESSAGES_INDEX,
        id=str(message.pk),
        document=message_to_doc(message),
        refresh=True,  # OK for learning; later use refresh='false' + periodic refresh
    )

def delete_message_from_index(message_id):
    es = get_es()
    try:
        es.delete(index=MESSAGES_INDEX, id=str(message_id), refresh=True)
    except Exception:
        pass  # already gone

def ensure_index():
    es = get_es()

    if es.indices.exists(index=MESSAGES_INDEX):
        print(f"Index '{MESSAGES_INDEX}' already exists.")
        return


    es.indices.create(
        index=MESSAGES_INDEX,
        mappings=MESSAGES_MAPPING["mappings"],
    )

    print(f"Index '{MESSAGES_INDEX}' created successfully.")
