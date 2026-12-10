MESSAGES_INDEX = 'messages'

MESSAGES_MAPPING = {
    'mappings': {
        'properties': {
            'message_id': {'type': 'integer'},
            'chat_id': {'type': 'integer'},
            'chat_type': {'type': 'keyword'},
            'chat_name': {'type': 'text', 'fields': {'raw': {'type': 'keyword'}}},
            'sender_id': {'type': 'integer'},
            'sender_username': {'type': 'keyword'},
            'text': {'type': 'text'},
            'date_created': {'type': 'date'},
            'is_deleted': {'type': 'boolean'},
        }
    }
}
