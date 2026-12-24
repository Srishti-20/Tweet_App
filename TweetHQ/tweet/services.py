from .models import Tweet
from .validators import validate_photo_content
from django.db import transaction
from .media import schedule_photo_cleanup
import logging
from TweetHQ.request_context import get_request_id

logger = logging.getLogger(__name__)


def _log_tweet_event(*, action, tweet_id, using):
    request_id = get_request_id()

    def log_event():
        logger.info(
            "Tweet %s",
            action,
            extra={
                "event": f"tweet.{action}",
                "tweet_id": tweet_id,
                "request_id": request_id,
            },
        )

    transaction.on_commit(
        log_event,
        using=using,
        robust=True,
    )

def create_tweet(*, user, text, photo=None):
    validate_photo_content(photo)

    tweet = Tweet(
        user=user,
        text=text,
        photo=photo
    )

    tweet.full_clean()
    tweet.save()

    _log_tweet_event(
        action="created",
        tweet_id=tweet.pk,
        using=tweet._state.db,
    )

    return tweet

_UNSET = object()


@transaction.atomic
def update_tweet(
    *,
    user,
    tweet_id,
    text=_UNSET,
    photo=_UNSET,
):
    tweet = Tweet.objects.select_for_update().get(
        pk=tweet_id,
        user=user,
    )

    old_photo_name = tweet.photo.name
    storage = tweet.photo.storage

    if text is not _UNSET:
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

    _log_tweet_event(
        action="updated",
        tweet_id=tweet.pk,
        using=tweet._state.db,
    )

    return tweet

@transaction.atomic
def delete_tweet(*, user, tweet_id):
    tweet = Tweet.objects.select_for_update().get(
        pk=tweet_id,
        user=user,
    )

    deleted_id = tweet.pk
    database = tweet._state.db

    tweet.delete()

    _log_tweet_event(
        action="deleted",
        tweet_id=deleted_id,
        using=database,
    )