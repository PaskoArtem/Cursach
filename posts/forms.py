from django import forms
from .models import Post, PostMedia

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("caption",)
        widgets = {"caption": forms.Textarea(attrs={"rows": 3, "placeholder": "Что нового?"})}

class PostMediaForm(forms.ModelForm):
    class Meta:
        model = PostMedia
        fields = ("file",)
