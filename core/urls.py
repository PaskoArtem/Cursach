from django.urls import path
from .views import feed, search
urlpatterns = [path("", feed, name="feed"), path("search/", search, name="search")]
