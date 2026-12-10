from rest_framework.serializers import ModelSerializer, PrimaryKeyRelatedField, SerializerMethodField
from users.serializers import CustomUserSerializer
from ..models.member import ChatMember, ChatAdmin

    
class ChatMemberSerializer(ModelSerializer):
    user = CustomUserSerializer(read_only=True)
    is_admin = SerializerMethodField()
    admin_role = SerializerMethodField()
    admin_id = SerializerMethodField()
    is_owner = SerializerMethodField()

    class Meta:
        model = ChatMember
        fields = [
            'id', 'user', 'chat_id', 'user_id', 'joined_at', 'left_at',
            'is_admin', 'admin_role', 'admin_id', 'is_owner'
        ]
        read_only_fields = ['id', 'joined_at', 'is_admin', 'admin_role', 'admin_id']

    def _active_admin(self, obj):
        admin = getattr(obj, 'admin', None)
        if not admin:
            return None
        if getattr(admin, 'is_deleted', False):
            return None
        return admin

    def get_is_admin(self, obj):
        return self._active_admin(obj) is not None

    def get_admin_role(self, obj):
        admin = self._active_admin(obj)
        return admin.role if admin else None

    def get_admin_id(self, obj):
        admin = self._active_admin(obj)
        return admin.pk if admin else None

    def get_is_owner(self, obj):
        admin = self._active_admin(obj)
        return admin.role == ChatAdmin.Role.OWNER if admin else None

class ChatAdminSerializer(ModelSerializer):
    member = ChatMemberSerializer(read_only=True)
    member_id = PrimaryKeyRelatedField(queryset=ChatMember.objects.all(), source='member', write_only=True)
    class Meta:
        model = ChatAdmin
        fields = ['id', 'member_id', 'member', 'role', 'date_created']
        read_only_fields = ['id', 'date_created', 'member']
