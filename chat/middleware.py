from urllib.parse import parse_qs
from channels.db import database_sync_to_async
from channels.security.websocket import OriginValidator
from django.contrib.auth.models import AnonymousUser
from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTAuthMiddleware:
    def __init__(self, app):
        self.app = app

    @database_sync_to_async
    def get_user_from_token(self, token):
        try:
            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            return jwt_auth.get_user(validated_token)

        except Exception:
            return AnonymousUser()

    async def __call__(self, scope, receive, send):
        query_params = parse_qs(
            scope.get('query_string', b'').decode()
        )

        token = query_params.get('token', [None])[0]

        scope['user'] = (
            await self.get_user_from_token(token)
            if token
            else AnonymousUser()
        )

        return await self.app(scope, receive, send)

class ConfigurableOriginValidator(OriginValidator):
    def valid_origin(self, parsed_origin):
        if parsed_origin is None:
            return settings.WS_ALLOW_MISSING_ORIGIN
        return super().valid_origin(parsed_origin)
