from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone

def story_expiry():
    return timezone.now() + timedelta(hours=24)

class Story(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stories")
    media = models.FileField(upload_to="stories/%Y/%m/")
    media_type = models.CharField(max_length=10, choices=[("image", "Фото"), ("video", "Видео")], default="image")
    caption = models.CharField(max_length=180, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=story_expiry, db_index=True)
    class Meta:
        ordering = ("-created_at",)
    @property
    def is_active(self):
        return self.expires_at > timezone.now()
