from django.urls import path
from .views import create_post, delete_post, post_detail
urlpatterns = [
    path("create/", create_post, name="create_post"),
    path("<int:pk>/", post_detail, name="post_detail"),
    path("<int:pk>/delete/", delete_post, name="delete_post"),
]
