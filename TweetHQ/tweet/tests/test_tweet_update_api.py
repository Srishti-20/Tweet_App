from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class TweetUpdateAPITests(APITestCase):

    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        settings_override = override_settings(
            MEDIA_ROOT=temp_dir.name
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.user = User.objects.create_user(
            username="updateapiuser"
        )

        self.other_user = User.objects.create_user(
            username="otheruser"
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Original tweet",
            photo=self.create_photo("original.png"),
        )

        self.old_photo_name = self.tweet.photo.name
        self.storage = self.tweet.photo.storage

        self.client.force_login(self.user)

        self.url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet.pk},
        )

    def create_photo(self, filename):
        buffer = BytesIO()

        Image.new("RGB", (20, 20)).save(
            buffer,
            format="PNG",
        )

        return SimpleUploadedFile(
            filename,
            buffer.getvalue(),
            content_type="image/png",
        )

    def assert_tweet_unchanged(self):
        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.text, "Original tweet")
        self.assertEqual(self.tweet.user, self.user)
        self.assertEqual(
            self.tweet.photo.name,
            self.old_photo_name,
        )

        self.assertTrue(
            self.storage.exists(self.old_photo_name)
        )

    def test_owner_can_update_text(self):
        response = self.client.patch(
            self.url,
            {"text": "Updated tweet"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.text, "Updated tweet")
        self.assertEqual(
            self.tweet.photo.name,
            self.old_photo_name,
        )

        self.assertTrue(
            self.storage.exists(self.old_photo_name)
        )

    def test_anonymous_user_cannot_update_tweet(self):
        self.client.logout()

        response = self.client.patch(
            self.url,
            {"text": "Unauthorized update"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assert_tweet_unchanged()

    def test_non_owner_cannot_update_tweet(self):
        self.client.force_login(self.other_user)

        response = self.client.patch(
            self.url,
            {
                "text": "Unauthorized update",
                "photo": None,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assert_tweet_unchanged()

    def test_owner_cannot_be_overridden(self):
        response = self.client.patch(
            self.url,
            {
                "text": "Updated tweet",
                "author_id": self.other_user.pk,
                "user": self.other_user.pk,
                "user_id": self.other_user.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.user, self.user)
        self.assertEqual(
            response.data["author_id"],
            self.user.pk,
        )

    def test_invalid_update_is_rejected(self):
        invalid_payloads = [
            {},
            {"text": ""},
            {"text": "   "},
            {"text": "x" * 241},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.patch(
                    self.url,
                    payload,
                    format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assert_tweet_unchanged()

    def test_photo_replacement_preserves_text(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                self.url,
                {
                    "photo": self.create_photo("replacement.png")
                },
                format="multipart",
            )

            self.assertEqual(response.status_code, 200)

            self.assertTrue(
                self.storage.exists(self.old_photo_name)
            )

        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.text, "Original tweet")

        self.assertNotEqual(
            self.tweet.photo.name,
            self.old_photo_name,
        )

        self.assertTrue(
            self.storage.exists(self.tweet.photo.name)
        )

        self.assertFalse(
            self.storage.exists(self.old_photo_name)
        )

    def test_photo_removal_preserves_text(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                self.url,
                {"photo": None},
                format="json",
            )

            self.assertEqual(response.status_code, 200)

            self.assertTrue(
                self.storage.exists(self.old_photo_name)
            )

        self.tweet.refresh_from_db()

        self.assertEqual(self.tweet.text, "Original tweet")
        self.assertFalse(self.tweet.photo)
        self.assertIsNone(response.data["photo_url"])

        self.assertFalse(
            self.storage.exists(self.old_photo_name)
        )

    def test_invalid_image_preserves_original_tweet(self):
        photo = SimpleUploadedFile(
            "fake.png",
            b"Invalid image content",
            content_type="image/png",
        )

        response = self.client.patch(
            self.url,
            {"photo": photo},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("photo", response.data)

        self.assert_tweet_unchanged()

    def test_update_nonexistent_tweet_returns_not_found(self):
        url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet.pk + 999},
        )

        response = self.client.patch(
            url,
            {"text": "Updated tweet"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_update_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.patch(
            self.url,
            {"text": "Missing CSRF token"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn("CSRF", str(response.data["detail"]))

        self.assert_tweet_unchanged()