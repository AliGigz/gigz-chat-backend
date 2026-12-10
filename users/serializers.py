from rest_framework.serializers import ModelSerializer, SerializerMethodField
from .models import CustomUser, Profile


class ProfileSerializer(ModelSerializer):
    class Meta:
        model = Profile
        fields = ['id', 'image', 'date_created']


class CustomUserSerializer(ModelSerializer):
    profile_images = SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'firstname', 'lastname', 'bio', 'profile_images', 'password', 'date_created']
        extra_kwargs = {
            'password': {'write_only': True},
        }

    def get_profile_images(self, obj):
        profiles = Profile.all_objects.filter(user=obj, is_deleted=False).order_by('-date_created')

        return ProfileSerializer(profiles, many=True, context=self.context).data

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user
