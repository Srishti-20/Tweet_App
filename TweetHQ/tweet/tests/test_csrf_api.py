from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class CSRFTokenAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("tweet_api:csrf_token")
        self.tweet_url = reverse("tweet_api:tweet_list")

    def test_anonymous_user_can_obtain_csrf_token(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        token = response.json()["csrf_token"]

        self.assertIsInstance(token, str)
        self.assertTrue(token)

        self.assertIn(
            settings.CSRF_COOKIE_NAME,
            response.cookies,
        )

        self.assertNotEqual(
            token,
            response.cookies[settings.CSRF_COOKIE_NAME].value,
        )

    def test_csrf_response_is_not_cached(self):
        response = self.client.get(self.url)

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

        self.assertIn(
            "private",
            response["Cache-Control"],
        )

    def test_post_method_is_not_allowed(self):
        response = self.client.post(
            self.url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 405)

    def test_csrf_token_allows_authenticated_write(self):
        user = User.objects.create_user(
            username="csrfapiuser"
        )

        client = APIClient(enforce_csrf_checks=True)
        client.force_login(user)

        token_response = client.get(self.url)
        csrf_token = token_response.json()["csrf_token"]

        response = client.post(
            self.tweet_url,
            {"text": "CSRF protected tweet"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Tweet.objects.filter(
                user=user,
                text="CSRF protected tweet",
            ).exists()
        )

    def test_csrf_token_does_not_authenticate_guest(self):
        client = APIClient(enforce_csrf_checks=True)

        token_response = client.get(self.url)
        csrf_token = token_response.json()["csrf_token"]

        response = client.post(
            self.tweet_url,
            {"text": "Unauthorized tweet"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Tweet.objects.exists())