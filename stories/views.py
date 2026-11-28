from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import StoryForm
from .models import Story
from core.views import grouped_stories

@login_required
def story_list(request):
    story_groups, story_payload = grouped_stories()
    return render(request, "stories/list.html", {
        "story_groups": story_groups, "story_payload": story_payload,
    })

@login_required
def story_create(request):
    form = StoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        story = form.save(commit=False)
        story.author = request.user
        story.media_type = "video" if story.media.name.lower().endswith((".mp4", ".webm", ".mov")) else "image"
        story.save()
        return redirect("story_list")
    return render(request, "stories/create.html", {"form": form})

@login_required
def story_delete(request, pk):
    story = get_object_or_404(Story, pk=pk, author=request.user)
    if request.method == "POST":
        story.delete()
    return redirect("story_list")
