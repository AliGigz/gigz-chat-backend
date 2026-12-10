from django.contrib import admin
from .models.chat import Chat, ChatProfileImage
from .models.member import ChatMember, ChatAdmin
from .models.message import Message, MediaContent, TextContent

admin.site.register(Chat)
admin.site.register(ChatProfileImage)

admin.site.register(ChatMember)
admin.site.register(ChatAdmin)

admin.site.register(Message)
admin.site.register(TextContent)
admin.site.register(MediaContent)
