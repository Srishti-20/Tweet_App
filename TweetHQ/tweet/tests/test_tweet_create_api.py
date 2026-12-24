from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from ..models import Tweet
from ..validators import MAX_PHOTO_SIZE_BYTES


class TweetCreateAPITests(APITestCase):

    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        settings_override = override_settings(
            MEDIA_ROOT=temp_dir.name
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.password = "Test-password-123!"

        self.user = User.objects.create_user(
            username="createapiuser",
            password=self.password,
        )

        self.client.force_login(self.user)
        self.url = reverse("tweet_api:tweet_list")

    def test_authenticated_user_can_create_tweet(self):
        response = self.client.post(
            self.url,
            {"text": "My API tweet"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        tweet = Tweet.objects.get()

        self.assertEqual(tweet.user, self.user)
        self.assertEqual(tweet.text, "My API tweet")
        self.assertEqual(response.data["id"], tweet.pk)
        self.assertIsNone(response.data["photo_url"])

    def test_client_cannot_override_tweet_owner(self):
        another_user = User.objects.create_user(
            username="anotherowner"
        )

        response = self.client.post(
            self.url,
            {
                "text": "Ownership test",
                "author_id": another_user.pk,
                "user": another_user.pk,
                "user_id": another_user.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        tweet = Tweet.objects.get()

        self.assertEqual(tweet.user, self.user)
        self.assertEqual(
            response.data["author_id"],
            self.user.pk,
        )

    def test_invalid_text_is_rejected(self):
        invalid_payloads = [
            {},
            {"text": ""},
            {"text": "    "},
            {"text": "x" * 241},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    self.url,
                    payload,
                    format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("text", response.data)
                self.assertFalse(Tweet.objects.exists())

    def test_valid_image_upload(self):
        buffer = BytesIO()
        Image.new("RGB", (20, 20)).save(
            buffer,
            format="PNG",
        )

        photo = SimpleUploadedFile(
            "test.png",
            buffer.getvalue(),
            content_type="image/png",
        )

        response = self.client.post(
            self.url,
            {
                "text": "Tweet with image",
                "photo": photo,
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)

        tweet = Tweet.objects.get()

        self.assertTrue(
            tweet.photo.storage.exists(tweet.photo.name)
        )

        self.assertIsNotNone(response.data["photo_url"])

    def test_invalid_image_is_rejected(self):
        photo = SimpleUploadedFile(
            "fake.png",
            b"Not a valid image",
            content_type="image/png",
        )

        response = self.client.post(
            self.url,
            {"text": "Invalid image", "photo": photo},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("photo", response.data)
        self.assertFalse(Tweet.objects.exists())

    def test_oversized_image_is_rejected(self):
        photo = SimpleUploadedFile(
            "large.png",
            b"x" * (MAX_PHOTO_SIZE_BYTES + 1),
            content_type="image/png",
        )

        response = self.client.post(
            self.url,
            {"text": "Oversized image", "photo": photo},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("photo", response.data)
        self.assertIn("5 MiB", str(response.data["photo"]))
        self.assertFalse(Tweet.objects.exists())

    def test_authenticated_request_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.post(
            self.url,
            {"text": "Missing CSRF token"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn("CSRF", str(response.data["detail"]))
        self.assertFalse(Tweet.objects.exists())

    def test_authenticated_request_with_valid_csrf_succeeds(self):
        client = APIClient(enforce_csrf_checks=True)

        login_url = reverse("login")
        client.get(login_url)

        csrf_token = client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        login_response = client.post(
            login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(login_response.status_code, 302)

        csrf_token = client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        response = client.post(
            self.url,
            {"text": "Valid CSRF request"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Tweet.objects.filter(
                user=self.user,
                text="Valid CSRF request",
            ).exists()
        )