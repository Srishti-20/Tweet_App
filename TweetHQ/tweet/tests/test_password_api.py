from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase


class PasswordChangeAPITests(APITestCase):

    def setUp(self):
        self.old_password = "Q8!b3mZ7@old"
        self.new_password = "V9@k4nT6!new"

        self.user = User.objects.create_user(
            username="passwordapiuser",
            password=self.old_password,
        )

        self.client = APIClient(enforce_csrf_checks=True)
        self.client.force_login(self.user)

        self.url = reverse("tweet_api:change_password")
        self.csrf_url = reverse("tweet_api:csrf_token")
        self.me_url = reverse("tweet_api:me")
        self.login_url = reverse("tweet_api:login")

        self.payload = {
            "old_password": self.old_password,
            "new_password1": self.new_password,
            "new_password2": self.new_password,
        }

    def get_csrf_token(self, client=None):
        if client is None:
            client = self.client

        return client.get(self.csrf_url).json()["csrf_token"]

    def change_password(self, **overrides):
        return self.client.post(
            self.url,
            {**self.payload, **overrides},
            format="json",
            HTTP_X_CSRFTOKEN=self.get_csrf_token(),
        )

    def assert_password_unchanged(self):
        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.old_password)
        )

    def test_password_change_preserves_current_session(self):
        old_session_key = self.client.session.session_key

        response = self.change_password()

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.new_password)
        )

        self.assertFalse(
            self.user.check_password(self.old_password)
        )

        self.assertNotEqual(
            self.user.password,
            self.new_password,
        )

        self.assertNotEqual(
            self.client.session.session_key,
            old_session_key,
        )

        self.assertFalse(
            Session.objects.filter(
                session_key=old_session_key
            ).exists()
        )

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(self.user.pk),
        )

        self.assertEqual(
            self.client.get(self.me_url).status_code,
            200,
        )

        self.assertEqual(
            set(response.data.keys()),
            {"detail"},
        )

    def test_incorrect_current_password_is_rejected(self):
        response = self.change_password(
            old_password="incorrect-password"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("old_password", response.data)

        self.assert_password_unchanged()

    def test_invalid_new_passwords_are_rejected(self):
        invalid_payloads = [
            {
                "new_password2": "Different-password-123!"
            },
            {
                "new_password1": "12345678",
                "new_password2": "12345678",
            },
            {
                "new_password1": "",
                "new_password2": "",
            },
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.change_password(**payload)

                self.assertEqual(response.status_code, 400)
                self.assert_password_unchanged()

    def test_missing_required_fields_are_rejected(self):
        response = self.client.post(
            self.url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=self.get_csrf_token(),
        )

        self.assertEqual(response.status_code, 400)

        for field in (
            "old_password",
            "new_password1",
            "new_password2",
        ):
            self.assertIn(field, response.data)

        self.assert_password_unchanged()

    def test_other_sessions_are_invalidated(self):
        second_client = APIClient()
        second_client.force_login(self.user)

        self.assertEqual(
            second_client.get(self.me_url).status_code,
            200,
        )

        self.assertEqual(
            self.change_password().status_code,
            200,
        )

        self.assertEqual(
            second_client.get(self.me_url).status_code,
            403,
        )

        self.assertEqual(
            self.client.get(self.me_url).status_code,
            200,
        )

    def test_only_new_password_works_for_login(self):
        self.assertEqual(
            self.change_password().status_code,
            200,
        )

        client = APIClient(enforce_csrf_checks=True)
        token = self.get_csrf_token(client)

        old_login = client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.old_password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(old_login.status_code, 400)

        new_login = client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.new_password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(new_login.status_code, 200)

    def test_anonymous_user_cannot_change_password(self):
        self.client.logout()

        response = self.change_password()

        self.assertEqual(response.status_code, 403)
        self.assert_password_unchanged()

    def test_password_change_without_csrf_is_rejected(self):
        self.get_csrf_token()

        response = self.client.post(
            self.url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assert_password_unchanged()

    def test_client_cannot_change_another_users_password(self):
        other_user = User.objects.create_user(
            username="otheruser",
            password="R7!another@password",
        )

        other_password_hash = other_user.password

        response = self.change_password(
            user_id=other_user.pk,
            id=other_user.pk,
        )

        self.assertEqual(response.status_code, 200)

        other_user.refresh_from_db()
        self.user.refresh_from_db()

        self.assertEqual(
            other_user.password,
            other_password_hash,
        )

        self.assertTrue(
            self.user.check_password(self.new_password)
        )