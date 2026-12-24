from .models import Tweet
from .validators import validate_photo_content
from django.db import transaction
from .media import schedule_photo_cleanup

def create_tweet(*, user, text, photo=None):
    validate_photo_content(photo)

    tweet = Tweet(
        user=user,
        text=text,
        photo=photo
    )

    tweet.full_clean()
    tweet.save()

    return tweet

_UNSET = object()


@transaction.atomic
def update_tweet(*, user, tweet_id, text, photo=_UNSET):
    tweet = Tweet.objects.select_for_update().get(
        pk=tweet_id,
        user=user,
    )

    old_photo_name = tweet.photo.name
    storage = tweet.photo.storage

    tweet.text = text

    if photo is not _UNSET:
        validate_photo_content(photo)
        tweet.photo = photo

    tweet.full_clean()
    tweet.save()

    if old_photo_name and old_photo_name != tweet.photo.name:
        schedule_photo_cleanup(
            storage=storage,
            name=old_photo_name,
            using=tweet._state.db,
        )

    return tweet

def delete_tweet(*, user, tweet_id):
    tweet = Tweet.objects.get(
        pk=tweet_id,
        user=user
    )

    tweet.delete()