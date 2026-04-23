from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/chat/', views.chat_api, name='chat_api'),
    path('api/chat/stream/', views.chat_stream, name='chat_stream'),
    path('api/models/', views.get_models, name='get_models'),
]
