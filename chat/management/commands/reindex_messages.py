from django.core.management.base import BaseCommand
from ...models.message import Message
from ...search.indexer import ensure_index, index_message

class Command(BaseCommand):
    def handle(self, *args, **options):
        ensure_index()
        qs = (
            Message.objects.filter(is_deleted=False, sent=True)
            .select_related('chat', 'sender')
            .prefetch_related('text_contents')
        )
        for msg in qs.iterator(chunk_size=200):
            if not (msg.text or '').strip():
                continue
            index_message(msg)
        self.stdout.write(self.style.SUCCESS('Done'))
