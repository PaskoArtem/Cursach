from django.core.management.base import BaseCommand
from django.utils import timezone
from stories.models import Story

class Command(BaseCommand):
    help = "Удаляет истории, срок действия которых истёк."

    def handle(self, *args, **options):
        expired = Story.objects.filter(expires_at__lte=timezone.now())
        count = expired.count()
        expired.delete()
        self.stdout.write(self.style.SUCCESS(f"Удалено историй: {count}"))
