from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from ..serializers.member import ChatAdminSerializer
from ..models.member import ChatMember
from ..services.admin_service import AdminService
from ..selectors.admin_selectors import AdminSelector


class AdminViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = ChatAdminSerializer

    def get_queryset(self):
        return AdminSelector.get_admins()

    def destroy(self, request, *args, **kwargs):
        admin = self.get_object()
        AdminService.delete(admin, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def create(self, request, *args, **kwargs):
        member = get_object_or_404(ChatMember, pk=request.data.get('member'))
        admin, created = AdminService.create(member, request.user)
        serializer = self.get_serializer(admin)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=False, methods=['POST'])
    def add_admin(self, request, *args, **kwargs):
        member = get_object_or_404(ChatMember, pk=request.data.get('member'))
        admin, created = AdminService.create(member, request.user)
        serializer = self.get_serializer(admin)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=False, methods=['POST'])
    def remove_admin(self, request, *args, **kwargs):
        member = get_object_or_404(ChatMember, pk=request.data.get('member'))
        AdminService.delete_by_member(member, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
