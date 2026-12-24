from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from tweet.models import Tweet


class Command(BaseCommand):
    help = "Detect and optionally remove orphaned tweet images."

    def add_arguments(self, parser):
        parser.add_argument(
            "--delete",
            action="store_true",
            help="Delete orphaned images instead of only reporting them.",
        )

    def handle(self, *args, **options):
        storage = Tweet._meta.get_field("photo").storage
        delete = options["delete"]

        cutoff = timezone.now() - timedelta(hours=24)

        used_images = set(
            Tweet.objects.exclude(photo__isnull=True)
            .exclude(photo="")
            .values_list("photo", flat=True)
        )

        try:
            _, filenames = storage.listdir("photos")
        except FileNotFoundError:
            filenames = []

        orphaned_count = 0
        deleted_count = 0
        recent_count = 0

        for filename in sorted(filenames):
            name = f"photos/{filename}"

            if name in used_images:
                continue

            if storage.get_modified_time(name) > cutoff:
                recent_count += 1
                continue

            orphaned_count += 1

            self.stdout.write(f"Orphaned image: {name}")

            if delete:
                if not Tweet.objects.filter(photo=name).exists():
                    storage.delete(name)
                    deleted_count += 1

        self.stdout.write(f"Orphaned images: {orphaned_count}")
        self.stdout.write(f"Recently uploaded files skipped: {recent_count}")
        self.stdout.write(f"Deleted images: {deleted_count}")

        if not delete:
            self.stdout.write(
                self.style.WARNING(
                    "Dry run completed. No files were deleted."
                )
            )