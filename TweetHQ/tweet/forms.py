from django import forms
from .models import Tweet
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.contrib.auth.models import User
from .validators import validate_photo_content

class TweetPhotoField(forms.ImageField):

    def to_python(self, data):
        validate_photo_content(data)
        return super().to_python(data)

class TweetForm(forms.ModelForm):

    photo = TweetPhotoField(
        required=False,
        max_length=Tweet._meta.get_field("photo").max_length
    )

    class Meta:
        model = Tweet
        fields = ["text", "photo"]

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField()
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

class UsernameChangeForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["username"]

    def clean_username(self):
        username = self.cleaned_data["username"]

        if User.objects.filter(
            username__iexact=username
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "This username is already in use.",
                code="unique",
            )

        return username

class CustomPasswordChangeForm(PasswordChangeForm):
    class Meta:
        model = User
        fields = ['password']