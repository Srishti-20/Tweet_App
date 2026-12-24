from django.db import transaction

from .models import Tweet


def schedule_photo_cleanup(*, storage, name, using="default"):
    if not name:
        return

    def cleanup():
        if not Tweet.objects.using(using).filter(
            photo=name
        ).exists():
            storage.delete(name)

    transaction.on_commit(
        cleanup,
        using=using,
        robust=True
    )