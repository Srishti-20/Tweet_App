from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class UsernameChangeAPITests(APITestCase):

    def setUp(self):
        self.password = "Test-password-123!"

        self.user = User.objects.create_user(
            username="originaluser",
            email="original@example.com",
            password=self.password,
        )

        self.other_user = User.objects.create_user(
            username="otheruser"
        )

        self.client.force_login(self.user)

        self.url = reverse("tweet_api:change_username")
        self.me_url = reverse("tweet_api:me")

    def test_username_change_preserves_session_and_tweets(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="Existing tweet",
        )

        old_session_key = self.client.session.session_key

        response = self.client.patch(
            self.url,
            {"username": "updateduser"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        tweet.refresh_from_db()

        self.assertEqual(self.user.username, "updateduser")
        self.assertEqual(tweet.user_id, self.user.pk)

        self.assertEqual(
            self.client.session.session_key,
            old_session_key,
        )

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(self.user.pk),
        )

        account = self.client.get(self.me_url)

        self.assertEqual(account.data["username"], "updateduser")

        detail = self.client.get(
            reverse(
                "tweet_api:tweet_detail",
                kwargs={"pk": tweet.pk},
            )
        )

        self.assertEqual(detail.data["username"], "updateduser")

    def test_duplicate_username_is_rejected(self):
        usernames = [
            self.other_user.username,
            self.other_user.username.upper(),
        ]

        for username in usernames:
            with self.subTest(username=username):
                response = self.client.patch(
                    self.url,
                    {"username": username},
                    format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("username", response.data)

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "originaluser")

    def test_invalid_username_is_rejected(self):
        payloads = [
            {},
            {"username": ""},
            {"username": "   "},
            {"username": "invalid username!"},
            {"username": "x" * 151},
        ]

        for payload in payloads:
            with self.subTest(payload=payload):
                response = self.client.patch(
                    self.url,
                    payload,
                    format="json",
                )

                self.assertEqual(response.status_code, 400)

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "originaluser")

    def test_client_cannot_modify_other_account_fields(self):
        response = self.client.patch(
            self.url,
            {
                "username": "updateduser",
                "id": self.other_user.pk,
                "user_id": self.other_user.pk,
                "email": "changed@example.com",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.other_user.refresh_from_db()

        self.assertEqual(self.user.username, "updateduser")
        self.assertEqual(self.user.email, "original@example.com")
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)

        self.assertEqual(self.other_user.username, "otheruser")

        self.assertTrue(
            self.user.check_password(self.password)
        )

    def test_existing_username_is_allowed(self):
        response = self.client.patch(
            self.url,
            {"username": self.user.username},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_cannot_change_username(self):
        self.client.logout()

        response = self.client.patch(
            self.url,
            {"username": "unauthorized"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_username_change_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        client.get(reverse("tweet_api:csrf_token"))

        response = client.patch(
            self.url,
            {"username": "unauthorized"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "originaluser")

    def test_user_can_login_with_updated_username(self):
        response = self.client.patch(
            self.url,
            {"username": "updateduser"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        client = APIClient(enforce_csrf_checks=True)

        token = client.get(
            reverse("tweet_api:csrf_token")
        ).json()["csrf_token"]

        login_url = reverse("tweet_api:login")

        old_login = client.post(
            login_url,
            {
                "username": "originaluser",
                "password": self.password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(old_login.status_code, 400)

        new_login = client.post(
            login_url,
            {
                "username": "updateduser",
                "password": self.password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(new_login.status_code, 200)