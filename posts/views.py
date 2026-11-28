from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import PostForm
from .models import Post, PostMedia

def _media_kind(upload):
    name = upload.name.lower()
    if name.endswith((".mp4", ".webm", ".mov")):
        return PostMedia.VIDEO
    if name.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        return PostMedia.IMAGE
    raise ValueError("Поддерживаются изображения JPG/PNG/GIF/WEBP и видео MP4/WEBM/MOV.")

@login_required
def create_post(request):
    form = PostForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        uploads = request.FILES.getlist("media")
        if not form.cleaned_data["caption"].strip() and not uploads:
            form.add_error(None, "Добавьте текст или медиафайл.")
        else:
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            try:
                for index, upload in enumerate(uploads[:5]):
                    kind = _media_kind(upload)
                    PostMedia.objects.create(post=post, file=upload, media_type=kind, position=index)
            except ValueError as exc:
                post.delete()
                form.add_error(None, str(exc))
            else:
                return redirect("feed")
    return render(request, "posts/create.html", {"form": form})

@login_required
def post_detail(request, pk):
    post = get_object_or_404(Post.objects.select_related("author"), pk=pk)
    from interactions.models import Like
    return render(request, "posts/detail.html", {
            "post": post,
            "liked_by_me": Like.objects.filter(post=post, user=request.user).exists(),
        })

@login_required
@require_POST
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    post.delete()
    return redirect("profile", username=request.user.username)
