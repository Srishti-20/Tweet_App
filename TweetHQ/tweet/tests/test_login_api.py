from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class LoginAPITests(APITestCase):

    def setUp(self):
        self.password = "Test-password-123!"

        self.user = User.objects.create_user(
            username="loginapiuser",
            password=self.password,
        )

        self.client = APIClient(enforce_csrf_checks=True)

        self.login_url = reverse("tweet_api:login")
        self.csrf_url = reverse("tweet_api:csrf_token")
        self.tweet_url = reverse("tweet_api:tweet_list")

    def get_csrf_token(self):
        response = self.client.get(self.csrf_url)
        self.assertEqual(response.status_code, 200)

        return response.json()["csrf_token"]

    def login(self, token, payload=None):
        if payload is None:
            payload = {
                "username": self.user.username,
                "password": self.password,
            }

        return self.client.post(
            self.login_url,
            payload,
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_valid_credentials_create_authenticated_session(self):
        response = self.login(self.get_csrf_token())

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["id"], self.user.pk)
        self.assertEqual(
            response.data["username"],
            self.user.username,
        )

        self.assertNotIn("password", response.data)

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(self.user.pk),
        )

        self.assertIn(
            settings.SESSION_COOKIE_NAME,
            response.cookies,
        )

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_login_rotates_csrf_token(self):
        old_token = self.get_csrf_token()

        old_secret = self.client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        login_response = self.login(old_token)

        self.assertEqual(login_response.status_code, 200)

        new_token = login_response.data["csrf_token"]

        new_secret = self.client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        self.assertNotEqual(old_secret, new_secret)

        stale_response = self.client.post(
            self.tweet_url,
            {"text": "Stale token"},
            format="json",
            HTTP_X_CSRFTOKEN=old_token,
        )

        self.assertEqual(stale_response.status_code, 403)

        valid_response = self.client.post(
            self.tweet_url,
            {"text": "Authenticated API tweet"},
            format="json",
            HTTP_X_CSRFTOKEN=new_token,
        )

        self.assertEqual(valid_response.status_code, 201)

        self.assertTrue(
            Tweet.objects.filter(
                user=self.user,
                text="Authenticated API tweet",
            ).exists()
        )

    def test_invalid_credentials_return_generic_error(self):
        token = self.get_csrf_token()

        wrong_password = self.login(
            token,
            {
                "username": self.user.username,
                "password": "incorrect",
            },
        )

        unknown_user = self.login(
            token,
            {
                "username": "nonexistentuser",
                "password": "incorrect",
            },
        )

        self.assertEqual(wrong_password.status_code, 400)
        self.assertEqual(unknown_user.status_code, 400)

        self.assertEqual(
            wrong_password.data,
            unknown_user.data,
        )

        self.assertNotIn(
            SESSION_KEY,
            self.client.session,
        )

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.login(self.get_csrf_token())

        self.assertEqual(response.status_code, 400)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_without_csrf_header_is_rejected(self):
        self.get_csrf_token()

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_with_invalid_csrf_token_is_rejected(self):
        self.get_csrf_token()

        response = self.login("invalid-token")

        self.assertEqual(response.status_code, 403)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_missing_credentials_are_rejected(self):
        response = self.login(
            self.get_csrf_token(),
            payload={},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.data)
        self.assertIn("password", response.data)

    def test_get_method_is_not_allowed(self):
        response = self.client.get(
            self.login_url,
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, 405)