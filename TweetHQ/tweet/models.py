from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MaxLengthValidator
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual

class Tweet(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(
        max_length=240,
        validators=[MaxLengthValidator(240)]
    )    
    photo = models.ImageField(upload_to='photos/', blank = True, null = True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.user.username} - {self.text}'

    class Meta:
        indexes = [
            models.Index(
                fields=["-created_at", "-id"],
                name="tweet_feed_idx"
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=LessThanOrEqual(
                    Length("text"),
                    models.Value(240)
                ),
                name="tweet_text_max_length"
            ),

            models.CheckConstraint(
                condition=models.Q(text__regex=r"\S"),
                name="tweet_text_not_blank"
            ),
        ]