from django.conf import settings
from django.db import models

class Post(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    caption = models.TextField(blank=True, max_length=2200)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"Публикация #{self.pk} от {self.author}"

class PostMedia(models.Model):
    IMAGE = "image"
    VIDEO = "video"
    MEDIA_TYPES = [(IMAGE, "Фото"), (VIDEO, "Видео")]
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="media")
    file = models.FileField(upload_to="posts/%Y/%m/")
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPES, default=IMAGE)
    position = models.PositiveSmallIntegerField(default=0)
    def __str__(self):
        return f"Медиа публикации #{self.post_id}"
