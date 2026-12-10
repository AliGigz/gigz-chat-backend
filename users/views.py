from logging import getLogger
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from .models import CustomUser, Profile
from .serializers import CustomUserSerializer, ProfileSerializer
from .permissions import AllowAnyCreateElseIsAuthenticated


logger = getLogger(__name__)

class CustomUserViewset(ModelViewSet):
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
    permission_classes = [AllowAnyCreateElseIsAuthenticated]

    def destroy(self, request: Request, *args, **kwargs) -> Response:
        user = self.request.user
        user.is_deleted = True
        user.is_active = False
        logger.info('User with id of %s is being deleted', user.id)
        user.save(update_fields=['is_deleted', 'is_active'])
        logger.info('User with id of %s was deleted', user.id)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def partial_update(self, request: Request, *args, **kwargs) -> Response:
        user = request.user

        corrected_data = request.data.copy()
        protected_fields = ['is_deleted', 'profile', 'is_staff', 'is_superuser', 'password']
        for field in protected_fields:
            corrected_data.pop(field, None)

        new_bio = corrected_data.get('bio', None)
        if new_bio:
            logger.info('user with id of %s is updating bio. prev bio: %s', user.id, user.bio)

        serializer = self.get_serializer(user, data=corrected_data, partial=True)
        logger.info('User with id of %s is being updated, updated_fields was %s', user.id, corrected_data.keys())
        serializer.is_valid(raise_exception=True)
        serializer.save()

        logger.info('User with id of %s was updated, updated_fields was %s', user.id, corrected_data.keys())
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(methods=['GET'], detail=False)
    def search(self, request: Request, *args, **kwargs) -> Response:
        username = request.query_params.get("username", "")

        logger.info('Searching for users with username__icontains=%s', username)
        users = CustomUser.objects.filter(username__icontains=username, is_deleted=False, is_active=True).exclude(pk=request.user.pk)
        logger.info('Searched for users with username__icontains=%s', username)

        serializer = self.get_serializer(users, many=True)

        return Response(serializer.data)

    @action(methods=['POST'], detail=False)
    def add_profile(self, request: Request, *args, **kwargs) -> Response:
        user = request.user
        logger.info('New profile for user with id of %s is being created', user.id)
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        logger.info('New profile for user with id of %s has been created', user.id)

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(methods=['DELETE'], detail=False)
    def delete_profile(self, request: Request, *args, **kwargs) -> Response:
        profile_id = request.query_params.get('profile_id')

        if not profile_id:
            return Response({'detail': 'profile_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        profile = get_object_or_404(Profile.all_objects, pk=profile_id, user=request.user, is_deleted=False)

        profile.is_deleted = True
        profile.save(update_fields=['is_deleted'])

        logger.info('Profile with id of %s was deleted by user with id of %s', profile.id, request.user.id)

        return Response(status=status.HTTP_204_NO_CONTENT)
