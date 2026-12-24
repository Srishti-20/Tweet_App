from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Tweet
from .media import schedule_photo_cleanup


@receiver(
    post_delete,
    sender=Tweet,
    dispatch_uid="tweet_cleanup_deleted_photo"
)
def cleanup_deleted_tweet_photo(sender, instance, using, **kwargs):
    if instance.photo:
        schedule_photo_cleanup(
            storage=instance.photo.storage,
            name=instance.photo.name,
            using=using
        )