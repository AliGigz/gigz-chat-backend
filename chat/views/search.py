from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..selectors.member_selector import MemberSelector
from ..search.query import search_messages

class SearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        chat_id = request.query_params.get('chat_id')  # optional in-chat search
        if not q:
            return Response({'results': []})

        chat_ids = MemberSelector.active_chat_ids(request.user)
        if chat_id is not None:
            chat_id = int(chat_id)
            if chat_id not in chat_ids:
                return Response({'detail': 'Not found.'}, status=404)
            chat_ids = [chat_id]

        results = search_messages(chat_ids=chat_ids, q=q)
        return Response({'results': results})
