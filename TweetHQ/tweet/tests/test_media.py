from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.db import transaction
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from ..models import Tweet
from ..services import delete_tweet, update_tweet

class TweetMediaCleanupTests(TestCase):

    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        settings_override = override_settings(
            MEDIA_ROOT=temp_dir.name
        )

        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.user = User.objects.create_user(
            username="mediauser"
        )

        self.storage = Tweet._meta.get_field("photo").storage

        self.photo_name = self.storage.save(
            "photos/test.jpg",
            ContentFile(b"Test file content")
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Test tweet",
            photo=self.photo_name
        )

    def test_photo_deleted_after_tweet_deletion(self):
        with self.captureOnCommitCallbacks(execute=True):
            delete_tweet(
                user=self.user,
                tweet_id=self.tweet.pk
            )

            self.assertTrue(
                self.storage.exists(self.photo_name)
            )

        self.assertFalse(
            self.storage.exists(self.photo_name)
        )

    def test_shared_photo_is_preserved(self):
        Tweet.objects.create(
            user=self.user,
            text="Another tweet",
            photo=self.photo_name
        )

        with self.captureOnCommitCallbacks(execute=True):
            self.tweet.delete()

        self.assertTrue(
            self.storage.exists(self.photo_name)
        )

    def test_photo_preserved_on_rollback(self):
        tweet_id = self.tweet.pk

        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(RuntimeError):
                with transaction.atomic():
                    self.tweet.delete()
                    raise RuntimeError("Rollback test")

        self.assertTrue(
            self.storage.exists(self.photo_name)
        )

        self.assertTrue(
            Tweet.objects.filter(pk=tweet_id).exists()
        )

    def test_photo_deleted_on_user_deletion(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.user.delete()

        self.assertFalse(
            self.storage.exists(self.photo_name)
        )
    
    def test_replaced_photo_is_deleted_after_commit(self):
        buffer = BytesIO()
        Image.new("RGB", (20, 20)).save(buffer, format="PNG")

        photo = SimpleUploadedFile(
            "replacement.png",
            buffer.getvalue(),
            content_type="image/png",
        )

        with self.captureOnCommitCallbacks(execute=True):
            updated = update_tweet(
                user=self.user,
                tweet_id=self.tweet.pk,
                text="Updated tweet",
                photo=photo,
            )

            self.assertTrue(self.storage.exists(self.photo_name))

        self.assertFalse(self.storage.exists(self.photo_name))
        self.assertTrue(self.storage.exists(updated.photo.name))

    def test_removed_photo_is_deleted_after_commit(self):
        with self.captureOnCommitCallbacks(execute=True):
            update_tweet(
                user=self.user,
                tweet_id=self.tweet.pk,
                text="Updated tweet",
                photo=None,
            )

            self.assertTrue(self.storage.exists(self.photo_name))

        self.assertFalse(self.storage.exists(self.photo_name))

        self.tweet.refresh_from_db()
        self.assertFalse(self.tweet.photo)

    def test_text_only_edit_preserves_photo(self):
        with self.captureOnCommitCallbacks(execute=True):
            updated = update_tweet(
                user=self.user,
                tweet_id=self.tweet.pk,
                text="Updated text only",
            )

        self.assertEqual(updated.photo.name, self.photo_name)
        self.assertTrue(self.storage.exists(self.photo_name))

    def test_photo_preserved_when_edit_rolls_back(self):
        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(RuntimeError):
                with transaction.atomic():
                    update_tweet(
                        user=self.user,
                        tweet_id=self.tweet.pk,
                        text="Updated tweet",
                        photo=None,
                    )

                    raise RuntimeError("Rollback test")

        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.photo.name, self.photo_name)
        self.assertTrue(self.storage.exists(self.photo_name))