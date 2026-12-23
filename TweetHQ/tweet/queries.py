from django.db.models import Q
from .models import Tweet


def get_tweets(query=None):
    tweets = Tweet.objects.select_related("user")

    if query:
        tweets = tweets.filter(
            Q(text__icontains=query) |
            Q(user__username__icontains=query)
        )

    return tweets.order_by("-created_at", "-id")