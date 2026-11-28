from django.conf import settings
from django.db import models

class Notification(models.Model):
    LIKE = "like"
    COMMENT = "comment"
    FOLLOW = "follow"
    MESSAGE = "message"
    TYPES = [(LIKE, "Лайк"), (COMMENT, "Комментарий"), (FOLLOW, "Подписка"), (MESSAGE, "Сообщение")]
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="actions")
    notification_type = models.CharField(max_length=12, choices=TYPES)
    post_id = models.PositiveIntegerField(null=True, blank=True)
    text = models.CharField(max_length=180, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ("-created_at",)
