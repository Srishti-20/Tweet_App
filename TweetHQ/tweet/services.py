from .models import Tweet


def create_tweet(*, user, text, photo=None):
    tweet = Tweet(
        user=user,
        text=text,
        photo=photo
    )

    tweet.full_clean()
    tweet.save()

    return tweet

_UNSET = object()


def update_tweet(*, user, tweet_id, text, photo=_UNSET):
    tweet = Tweet.objects.get(
        pk=tweet_id,
        user=user
    )

    tweet.text = text

    if photo is not _UNSET:
        tweet.photo = photo

    tweet.full_clean()
    tweet.save()

    return tweet

def delete_tweet(*, user, tweet_id):
    tweet = Tweet.objects.get(
        pk=tweet_id,
        user=user
    )

    tweet.delete()