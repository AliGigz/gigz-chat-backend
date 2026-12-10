from elasticsearch import Elasticsearch
from django.conf import settings

def get_es():
    return Elasticsearch(
        settings.ELASTICSEARCH_HOST,
        request_timeout=10,
    )
