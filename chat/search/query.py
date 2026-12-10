from .client import get_es
from .indices import MESSAGES_INDEX


def search_messages(*, chat_ids, q, size=30):
    if not q or not str(q).strip() or not chat_ids:
        return []

    es = get_es()
    body = {
        'query': {
            'bool': {
                'must': [
                    {
                        'match': {
                            'text': {
                                'query': q,
                                'fuzziness': 'AUTO',
                            }
                        }
                    }
                ],
                'filter': [
                    {'terms': {'chat_id': list(chat_ids)}},
                    {'term': {'is_deleted': False}},
                ],
            }
        },
        'sort': [
            {'_score': {'order': 'desc'}},
            {'date_created': {'order': 'desc'}},
        ],
        'size': size,
    }
    res = es.search(index=MESSAGES_INDEX, body=body)
    hits = res.get('hits', {}).get('hits', [])
    return [h['_source'] for h in hits]
