from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from messaging.models import Message
from .models import Notification

@login_required
def notification_list(request):
    # Seed one notification per conversation for messages received before message alerts existed.
    latest_incoming = {}
    for message in Message.objects.filter(conversation__participants=request.user).exclude(
        sender=request.user
    ).select_related("sender").order_by("-created_at"):
        latest_incoming.setdefault(message.conversation_id, message)
    for message in latest_incoming.values():
        already_notified = Notification.objects.filter(
            recipient=request.user, actor=message.sender,
            notification_type=Notification.MESSAGE, text=message.text[:180],
            created_at__date=message.created_at.date(),
        ).exists()
        if not already_notified:
            Notification.objects.create(
                recipient=request.user, actor=message.sender,
                notification_type=Notification.MESSAGE, text=message.text[:180],
            )
    items = Notification.objects.filter(recipient=request.user).select_related("actor")
    if request.method == "POST":
        items.filter(is_read=False).update(is_read=True)
        return redirect("notifications")
    return render(request, "notifications/list.html", {"items": items})
