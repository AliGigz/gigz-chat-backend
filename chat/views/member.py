from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from ..serializers.member import ChatMemberSerializer
from ..services.member_service import MemberService
from ..selectors.member_selector import MemberSelector


class MemberViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = ChatMemberSerializer

    def get_queryset(self):
        return MemberSelector.get_members()

    def destroy(self, request, *args, **kwargs):
        member = self.get_object()
        MemberService.delete(member, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def create(self, request, *args, **kwargs):
        chat_pk = request.data.get('chat')
        user_pk = request.user.pk
        member, created = MemberService.create(user_pk, chat_pk, request.user)
        serializer = self.get_serializer(member)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=False, methods=["POST"])
    def add_member(self, request, *args, **kwargs):
        chat_pk = request.data.get('chat')
        user_pk = request.data.get('user')
        member, created = MemberService.create(user_pk, chat_pk, request.user)
        serializer = self.get_serializer(member)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
