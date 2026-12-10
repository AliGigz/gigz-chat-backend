from rest_framework.pagination import PageNumberPagination, CursorPagination


class ChatPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class MessagePagination(CursorPagination):
    page_size = 30
    page_size_query_param = 'page_size'
    max_page_size = 100
    ordering = '-date_created'