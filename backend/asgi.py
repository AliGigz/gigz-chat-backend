import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

django_asgi_app = get_asgi_application()

from django.conf import settings
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import OriginValidator
from chat.middleware import JWTAuthMiddleware
from chat.routing import websocket_urlpatterns
from chat.middleware import JWTAuthMiddleware, ConfigurableOriginValidator

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': OriginValidator(
        JWTAuthMiddleware(
            URLRouter(websocket_urlpatterns)
        ),
        settings.CORS_ALLOWED_ORIGINS,
    ),
})

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': ConfigurableOriginValidator(
        JWTAuthMiddleware(URLRouter(websocket_urlpatterns)),
        settings.CORS_ALLOWED_ORIGINS,
    ),
})