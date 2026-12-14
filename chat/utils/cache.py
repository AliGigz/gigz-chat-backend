from django.conf import settings
from django.core.cache import cache


def user_chats_key(user_id):
    return f"gigz:chat:list:user:{user_id}"


def public_chats_key():
    return "gigz:chat:list:public"


def get_cached(key):
    return cache.get(key)


def set_cached(key, value, ttl=None):
    if ttl is None:
        ttl = getattr(settings, "CHAT_LIST_CACHE_TTL", 60)
    cache.set(key, value, ttl)


def delete_cached(key):
    cache.delete(key)


def invalidate_user_chats(user_id):
    cache.delete(user_chats_key(user_id))


def invalidate_public_chats():
    cache.delete(public_chats_key())
