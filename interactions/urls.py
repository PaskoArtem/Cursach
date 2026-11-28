from django.urls import path
from .views import add_comment, toggle_follow, toggle_like
urlpatterns = [
    path("like/<int:post_id>/", toggle_like, name="toggle_like"),
    path("comment/<int:post_id>/", add_comment, name="add_comment"),
    path("follow/<str:username>/", toggle_follow, name="toggle_follow"),
]
