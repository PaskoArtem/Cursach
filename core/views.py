from collections import OrderedDict
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.utils import timezone
from accounts.models import User
from interactions.models import Follow, Like
from posts.models import Post
from stories.models import Story

def grouped_stories():
    stories = Story.objects.filter(expires_at__gt=timezone.now()).select_related("author").order_by("author_id", "created_at")
    groups = OrderedDict()
    payload = []
    for story in stories:
        groups.setdefault(story.author_id, {"author": story.author, "stories": []})["stories"].append(story)
        profile = getattr(story.author, "profile", None)
        payload.append({
            "id": story.id, "username": story.author.username,
            "avatar": profile.avatar.url if profile and profile.avatar else "",
            "url": story.media.url, "type": story.media_type,
            "caption": story.caption, "created": story.created_at.strftime("%H:%M"),
        })
    return list(groups.values()), payload

@login_required
def feed(request):
    posts = Post.objects.select_related("author", "author__profile").prefetch_related("media", "comments__user", "likes")
    posts = posts.annotate(liked_by_me=Exists(Like.objects.filter(post=OuterRef("pk"), user=request.user)))
    page = Paginator(posts.order_by("-created_at"), 10).get_page(request.GET.get("page"))
    story_groups, story_payload = grouped_stories()
    suggested_users = User.objects.exclude(pk=request.user.pk).exclude(
        pk__in=Follow.objects.filter(follower=request.user).values("following_id")
    )[:5]
    return render(request, "core/feed.html", {
        "page": page, "story_groups": story_groups, "story_payload": story_payload,
        "suggested_users": suggested_users,
    })

@login_required
def search(request):
    query = request.GET.get("q", "").strip()
    users = []
    if query:
        needle = _normalize(query)
        ranked = []
        for person in User.objects.select_related("profile"):
            profile = getattr(person, "profile", None)
            names = [person.username, profile.display_name if profile else ""]
            candidates = [_normalize(name) for name in names if name]
            distance = min((_name_distance(needle, name) for name in candidates), default=999)
            prefix_match = any(name.startswith(needle) for name in candidates)
            substring_match = any(needle in name for name in candidates)
            threshold = max(1, min(3, len(needle) // 3))
            if prefix_match or substring_match or distance <= threshold:
                ranked.append((0 if prefix_match else 1 if substring_match else 2, distance, person.username.casefold(), person))
        users = [row[-1] for row in sorted(ranked)[:20]]
    return render(request, "core/search.html", {"query": query, "users": users})


def _normalize(value):
    return value.casefold().replace("ё", "е").strip()


def _name_distance(left, right):
    """Levenshtein distance, using a single row to keep memory use small."""
    if len(left) > len(right):
        left, right = right, left
    previous = list(range(len(left) + 1))
    for row, char_right in enumerate(right, 1):
        current = [row]
        for col, char_left in enumerate(left, 1):
            current.append(min(current[-1] + 1, previous[col] + 1, previous[col - 1] + (char_left != char_right)))
        previous = current
    return previous[-1]
