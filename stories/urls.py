from django.urls import path
from .views import story_create, story_delete, story_list
urlpatterns = [
    path("", story_list, name="story_list"),
    path("create/", story_create, name="story_create"),
    path("<int:pk>/delete/", story_delete, name="story_delete"),
]
