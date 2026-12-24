from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import override_settings
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class TweetDeleteAPITests(APITestCase):

    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        settings_override = override_settings(
            MEDIA_ROOT=temp_dir.name
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.user = User.objects.create_user(
            username="deleteapiuser"
        )

        self.other_user = User.objects.create_user(
            username="otheruser"
        )

        self.storage = Tweet._meta.get_field("photo").storage

        self.photo_name = self.storage.save(
            "photos/delete-test.jpg",
            ContentFile(b"Test image content"),
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Tweet to delete",
            photo=self.photo_name,
        )

        self.tweet_id = self.tweet.pk

        self.url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet_id},
        )

        self.client.force_login(self.user)

    def assert_tweet_preserved(self):
        self.assertTrue(
            Tweet.objects.filter(pk=self.tweet_id).exists()
        )

        self.assertTrue(
            self.storage.exists(self.photo_name)
        )

    def test_owner_can_delete_tweet_and_image(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(self.url)

            self.assertEqual(response.status_code, 204)
            self.assertEqual(response.content, b"")

            self.assertFalse(
                Tweet.objects.filter(pk=self.tweet_id).exists()
            )

            self.assertTrue(
                self.storage.exists(self.photo_name)
            )

        self.assertFalse(
            self.storage.exists(self.photo_name)
        )

    def test_anonymous_user_cannot_delete_tweet(self):
        self.client.logout()

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 403)
        self.assert_tweet_preserved()

    def test_non_owner_cannot_delete_tweet(self):
        self.client.force_login(self.other_user)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 403)
        self.assert_tweet_preserved()

    def test_nonexistent_tweet_returns_not_found(self):
        url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet_id + 999},
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 404)

    def test_shared_image_is_preserved(self):
        another_tweet = Tweet.objects.create(
            user=self.other_user,
            text="Tweet sharing the image",
            photo=self.photo_name,
        )

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(self.url)

            self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Tweet.objects.filter(pk=self.tweet_id).exists()
        )

        self.assertTrue(
            Tweet.objects.filter(pk=another_tweet.pk).exists()
        )

        self.assertTrue(
            self.storage.exists(self.photo_name)
        )

    def test_repeated_deletion_returns_not_found(self):
        with self.captureOnCommitCallbacks(execute=True):
            first_response = self.client.delete(self.url)

        second_response = self.client.delete(self.url)

        self.assertEqual(first_response.status_code, 204)
        self.assertEqual(second_response.status_code, 404)

        self.assertFalse(
            Tweet.objects.filter(pk=self.tweet_id).exists()
        )

    def test_deletion_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.delete(self.url)

        self.assertEqual(response.status_code, 403)
        self.assertIn("CSRF", str(response.data["detail"]))

        self.assert_tweet_preserved()