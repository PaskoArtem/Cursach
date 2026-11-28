from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import User
from .models import Conversation, ConversationParticipant

@login_required
def inbox(request):
    rows = _conversation_rows(request.user)
    return render(request, "messaging/inbox.html", {"conversation_rows": rows})


def _conversation_rows(user, include_empty_id=None):
    conversations = Conversation.objects.filter(participants=user).annotate(
        message_count=Count("messages", distinct=True)
    ).order_by("-updated_at")
    by_person = {}
    for conversation in conversations:
        people = list(conversation.participants.select_related("profile"))
        other = next((person for person in people if person.pk != user.pk), None)
        if other is None or len(people) != 2:
            continue
        if conversation.message_count == 0 and conversation.pk != include_empty_id:
            continue
        candidate = {
            "conversation": conversation, "person": other,
            "last_message": conversation.messages.order_by("-created_at").first(),
        }
        existing = by_person.get(other.pk)
        if existing is None or (conversation.message_count, conversation.updated_at) > (
            existing["conversation"].message_count, existing["conversation"].updated_at
        ):
            by_person[other.pk] = candidate
    return sorted(by_person.values(), key=lambda row: row["conversation"].updated_at, reverse=True)

@login_required
def start_chat(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user:
        return redirect("inbox")
    candidates = Conversation.objects.filter(
        pk__in=ConversationParticipant.objects.filter(user=request.user).values("conversation_id")
    ).filter(
        pk__in=ConversationParticipant.objects.filter(user=other).values("conversation_id")
    ).distinct().annotate(
        participant_count=Count("participants", distinct=True)
    ).filter(participant_count=2)
    conversation = candidates.annotate(message_count=Count("messages", distinct=True)).order_by("-message_count", "-updated_at").first()
    if conversation is None:
        conversation = Conversation.objects.create()
        ConversationParticipant.objects.bulk_create([
            ConversationParticipant(conversation=conversation, user=request.user),
            ConversationParticipant(conversation=conversation, user=other),
        ])
    return redirect("conversation", conversation_id=conversation.pk)

@login_required
def conversation_view(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, participants=request.user)
    messages = conversation.messages.select_related("sender")
    peer = conversation.participants.exclude(pk=request.user.pk).select_related("profile").first()
    request.user.notifications.filter(notification_type="message", actor=peer, is_read=False).update(is_read=True)
    return render(request, "messaging/conversation.html", {
        "conversation": conversation, "chat_messages": messages, "peer": peer,
        "conversation_rows": _conversation_rows(request.user, include_empty_id=conversation.pk),
    })
