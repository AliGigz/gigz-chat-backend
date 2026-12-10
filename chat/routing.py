from django.urls import path
from .consumers.chat_consumer import ChatConsumer
from .consumers.user_consumer import UserConsumer

websocket_urlpatterns = [
    path('ws/chat/<int:chat_id>/', ChatConsumer.as_asgi()),
    path('ws/user/', UserConsumer.as_asgi()),
]
