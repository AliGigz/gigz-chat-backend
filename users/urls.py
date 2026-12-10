from django.urls import path
from . import views

urlpatterns = [
    path('<int:pk>/', views.CustomUserViewset.as_view({'get': 'retrieve'}), name='get-user'),
    path('search/', views.CustomUserViewset.as_view({'get': 'search'}), name='search-users'),
    path('create/', views.CustomUserViewset.as_view({'post': 'create'}), name='create-user'),
    path('update/', views.CustomUserViewset.as_view({'patch': 'partial_update'}), name='update-user'),
    path('delete/', views.CustomUserViewset.as_view({'delete': 'destroy'}), name='delete-user'),
    path('add_profile/', views.CustomUserViewset.as_view({'post': 'add_profile'}), name='add-profile-user'),
    path('delete_profile/', views.CustomUserViewset.as_view({'delete': 'delete_profile'}), name='delete-profile'),
]
