from django import forms
from .models import Profile

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name", "bio", "avatar")
        labels = {"display_name": "Отображаемое имя", "bio": "О себе", "avatar": "Аватар"}
        widgets = {"bio": forms.Textarea(attrs={"rows": 4, "placeholder": "Расскажите немного о себе…", "maxlength": 300})}
