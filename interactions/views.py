from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from accounts.models import User
from posts.models import Post
from notifications.models import Notification
from .models import Comment, Follow, Like

@login_required
@require_POST
def toggle_like(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    if not created:
        like.delete()
    liked = created
    count = post.likes.count()
    if liked and post.author_id != request.user.id:
        Notification.objects.create(recipient=post.author, actor=request.user,
            notification_type=Notification.LIKE, post_id=post.id)
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"liked": liked, "count": count, "post_id": post.id})
    return redirect(request.META.get("HTTP_REFERER", "/"))

@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    text = request.POST.get("text", "").strip()
    if not text:
        return JsonResponse({"error": "Комментарий не может быть пустым."}, status=400)
    if len(text) > 1000:
        return JsonResponse({"error": "Комментарий слишком длинный."}, status=400)
    comment = Comment.objects.create(user=request.user, post=post, text=text)
    if post.author_id != request.user.id:
        Notification.objects.create(recipient=post.author, actor=request.user,
            notification_type=Notification.COMMENT, post_id=post.id, text=text[:180])
    data = {"id": comment.id, "username": request.user.username, "text": comment.text,
            "created_at": comment.created_at.strftime("%d.%m.%Y %H:%M")}
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse(data, status=201)
    return redirect(request.META.get("HTTP_REFERER", "/"))

@login_required
@require_POST
def toggle_follow(request, username):
    target = get_object_or_404(User, username=username)
    if target != request.user:
        relation, created = Follow.objects.get_or_create(follower=request.user, following=target)
        if not created:
            relation.delete()
        else:
            Notification.objects.create(recipient=target, actor=request.user,
                notification_type=Notification.FOLLOW)
    return redirect("profile", username=username)
