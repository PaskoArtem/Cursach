from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import User
from posts.models import Post
from interactions.models import Follow
from .forms import ProfileForm
from .models import Profile

@login_required
def profile_view(request, username):
    person = get_object_or_404(User, username=username)
    profile, _ = Profile.objects.get_or_create(user=person)
    posts = Post.objects.filter(author=person).order_by("-created_at")
    return render(request, "profiles/profile.html", {
        "person": person, "profile": profile, "posts": posts,
        "followers_count": Follow.objects.filter(following=person).count(),
        "following_count": Follow.objects.filter(follower=person).count(),
        "is_following": Follow.objects.filter(follower=request.user, following=person).exists(),
    })

@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("profile", username=request.user.username)
    return render(request, "profiles/edit.html", {"form": form})
