from rest_framework.serializers import ModelSerializer, SerializerMethodField
from users.serializers import CustomUserSerializer
from ..models.chat import Chat, ChatProfileImage
from ..models.member import ChatMember
from ..selectors.member_selector import MemberSelector
from ..permissions.chat import can_post_in_chat, can_manage_chat


class ChatProfileImageSerializer(ModelSerializer):
    class Meta:
        model = ChatProfileImage
        fields = ['id', 'image', 'date_created']
        read_only_fields = ['id', 'date_created']


class ChatMemberBriefSerializer(ModelSerializer):
    user = CustomUserSerializer(read_only=True)
    is_admin = SerializerMethodField()
    admin_role = SerializerMethodField()
    admin_id = SerializerMethodField()

    class Meta:
        model = ChatMember
        fields = [
            'id',
            'user',
            'user_id',
            'joined_at',
            'left_at',
            'is_admin',
            'admin_role',
            'admin_id',
        ]
        read_only_fields = fields

    def _admin(self, obj):
        try:
            admin = obj.admin
        except Exception:
            return None
        if admin is None:
            return None
        if getattr(admin, 'is_out', False):
            return None
        if getattr(admin, 'is_deleted', False):
            return None
        return admin

    def get_is_admin(self, obj):
        return self._admin(obj) is not None

    def get_admin_role(self, obj):
        admin = self._admin(obj)
        return admin.role if admin else None

    def get_admin_id(self, obj):
        admin = self._admin(obj)
        return admin.pk if admin else None


class ChatSerializer(ModelSerializer):
    members = SerializerMethodField()
    profile_images = SerializerMethodField()
    can_post = SerializerMethodField()
    is_admin = SerializerMethodField()

    class Meta:
        model = Chat
        fields = [
            'id',
            'type',
            'name',
            'date_created',
            'date_updated',
            'bio',
            'is_public',
            'owner_id',
            'members',
            'profile_images',
            'can_post',
            'is_admin',
        ]
        read_only_fields = [
            'id',
            'date_created',
            'owner_id',
            'members',
            'profile_images',
            'can_post',
            'is_admin',
        ]

    def get_members(self, obj):
        qs = (
            obj.members.filter(is_deleted=False, left_at__isnull=True)
            .select_related('user', 'admin')
        )
        return ChatMemberBriefSerializer(qs, many=True, context=self.context).data

    def get_profile_images(self, obj):
        qs = obj.profile_images.filter(is_deleted=False).order_by('-date_created')
        return ChatProfileImageSerializer(qs, many=True, context=self.context).data

    def get_can_post(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if not user or not user.is_authenticated:
            return False

        if not MemberSelector.is_active_member(obj.id, user):
            return False

        if obj.type != Chat.ChatType.CHANNEL:
            return True

        return can_post_in_chat(obj, user)

    def get_is_admin(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not getattr(user, 'is_authenticated', False):
            return False
        return can_manage_chat(obj, user)
