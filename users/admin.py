from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .forms import CustomUserCreationForm, CustomUserChangeForm
from .models import CustomUser, Profile


class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = CustomUser
    list_display = ['username', 'password', 'is_staff', 'is_active', 'bio', 'is_deleted']
    list_filter = ['username', 'is_staff', 'is_active']
    fieldsets = [
        [None, {'fields': ['username', 'password', 'bio', 'is_deleted']}],
        ['Permissions', {'fields': ['is_staff', 'is_active', 'groups', 'user_permissions']}],
    ]
    add_fieldsets = [
        [None, {
            'classes': ['wide'],
            'fields': [
                'username', 'password1', 'password2', 'is_staff',
                'is_active', 'groups', 'user_permissions'
        ]}
        ],
    ]
    search_fields = ['username']
    ordering = ['-date_created']


admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Profile)
