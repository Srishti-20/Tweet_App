import os
from datetime import timedelta
from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from ..models import Tweet


class OrphanedMediaCleanupTests(TestCase):

    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        settings_override = override_settings(
            MEDIA_ROOT=temp_dir.name
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.storage = Tweet._meta.get_field("photo").storage

        self.user = User.objects.create_user(
            username="cleanupuser"
        )

        self.used_image = self.create_image(
            "used.jpg", old=True
        )

        self.orphaned_image = self.create_image(
            "orphaned.jpg", old=True
        )

        self.recent_image = self.create_image(
            "recent.jpg"
        )

        Tweet.objects.create(
            user=self.user,
            text="Tweet with image",
            photo=self.used_image,
        )

    def create_image(self, filename, old=False):
        name = self.storage.save(
            f"photos/{filename}",
            ContentFile(b"Test image content"),
        )

        if old:
            timestamp = (
                timezone.now() - timedelta(hours=48)
            ).timestamp()

            os.utime(
                self.storage.path(name),
                (timestamp, timestamp),
            )

        return name

    def test_dry_run_preserves_orphaned_image(self):
        output = StringIO()

        call_command(
            "cleanup_orphaned_media",
            stdout=output,
        )

        self.assertTrue(
            self.storage.exists(self.orphaned_image)
        )

        self.assertIn(
            "Orphaned images: 1",
            output.getvalue(),
        )

    def test_delete_removes_orphaned_image(self):
        call_command(
            "cleanup_orphaned_media",
            delete=True,
            stdout=StringIO(),
        )

        self.assertFalse(
            self.storage.exists(self.orphaned_image)
        )

    def test_referenced_image_is_preserved(self):
        call_command(
            "cleanup_orphaned_media",
            delete=True,
            stdout=StringIO(),
        )

        self.assertTrue(
            self.storage.exists(self.used_image)
        )

    def test_recent_image_is_preserved(self):
        call_command(
            "cleanup_orphaned_media",
            delete=True,
            stdout=StringIO(),
        )

        self.assertTrue(
            self.storage.exists(self.recent_image)
        )