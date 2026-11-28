from django.contrib import admin
from .models import Comment, Follow, Like
admin.site.register([Comment, Follow, Like])
