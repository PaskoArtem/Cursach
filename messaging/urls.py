from django.urls import path
from .views import conversation_view, inbox, start_chat
urlpatterns = [
    path("", inbox, name="inbox"),
    path("with/<str:username>/", start_chat, name="start_chat"),
    path("<int:conversation_id>/", conversation_view, name="conversation"),
]
