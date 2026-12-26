from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class LogoutAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="logoutapiuser"
        )

        self.client = APIClient(enforce_csrf_checks=True)
        self.client.force_login(self.user)

        self.logout_url = reverse("tweet_api:logout")
        self.csrf_url = reverse("tweet_api:csrf_token")
        self.tweet_url = reverse("tweet_api:tweet_list")

    def get_csrf_token(self, client=None):
        if client is None:
            client = self.client

        response = client.get(self.csrf_url)
        self.assertEqual(response.status_code, 200)

        return response.json()["csrf_token"]

    def logout_request(self):
        token = self.get_csrf_token()

        return self.client.post(
            self.logout_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_logout_invalidates_session(self):
        old_session_key = self.client.session.session_key

        response = self.logout_request()

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")

        self.assertFalse(
            Session.objects.filter(
                session_key=old_session_key
            ).exists()
        )

        self.assertNotIn(
            SESSION_KEY,
            self.client.session,
        )

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_protected_api_is_inaccessible_after_logout(self):
        self.assertEqual(
            self.logout_request().status_code,
            204,
        )

        token = self.get_csrf_token()

        response = self.client.post(
            self.tweet_url,
            {"text": "Unauthorized tweet"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Tweet.objects.exists())

        public_response = self.client.get(self.tweet_url)

        self.assertEqual(public_response.status_code, 200)

    def test_anonymous_user_cannot_logout(self):
        self.client.logout()

        response = self.logout_request()

        self.assertEqual(response.status_code, 403)

    def test_logout_without_csrf_is_rejected(self):
        self.get_csrf_token()

        response = self.client.post(
            self.logout_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(self.user.pk),
        )

    def test_get_does_not_logout_user(self):
        response = self.client.get(
            self.logout_url,
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, 405)

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(self.user.pk),
        )

    def test_logout_preserves_other_sessions(self):
        second_client = APIClient(enforce_csrf_checks=True)
        second_client.force_login(self.user)

        self.assertEqual(
            self.logout_request().status_code,
            204,
        )

        token = self.get_csrf_token(second_client)

        response = second_client.post(
            self.tweet_url,
            {"text": "Second session remains active"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 201)

    def test_old_session_cookie_cannot_be_reused(self):
        old_cookie = self.client.cookies[
            settings.SESSION_COOKIE_NAME
        ].value

        self.assertEqual(
            self.logout_request().status_code,
            204,
        )

        replay_client = APIClient(enforce_csrf_checks=True)

        replay_client.cookies[
            settings.SESSION_COOKIE_NAME
        ] = old_cookie

        token = self.get_csrf_token(replay_client)

        response = replay_client.post(
            self.tweet_url,
            {"text": "Reused session attempt"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Tweet.objects.exists())