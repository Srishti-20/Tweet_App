from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from ..models import Tweet


class RegistrationAPITests(APITestCase):

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

        self.url = reverse("tweet_api:register")
        self.csrf_url = reverse("tweet_api:csrf_token")
        self.tweet_url = reverse("tweet_api:tweet_list")

        self.password = "T8!zQ4#bM7@vL2"

        self.payload = {
            "username": "registerapiuser",
            "email": "register@example.com",
            "password1": self.password,
            "password2": self.password,
        }

    def get_csrf_token(self):
        response = self.client.get(self.csrf_url)

        self.assertEqual(response.status_code, 200)

        return response.json()["csrf_token"]

    def register(self, **overrides):
        token = self.get_csrf_token()

        payload = {
            **self.payload,
            **overrides,
        }

        return self.client.post(
            self.url,
            payload,
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_valid_registration_creates_user_and_session(self):
        response = self.register()

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(
            username=self.payload["username"]
        )

        self.assertEqual(
            user.email,
            self.payload["email"],
        )

        self.assertTrue(
            user.check_password(self.password)
        )

        self.assertNotEqual(
            user.password,
            self.password,
        )

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(user.pk),
        )

        self.assertEqual(
            set(response.data.keys()),
            {"id", "username", "csrf_token"},
        )

        self.assertEqual(response.data["id"], user.pk)

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user(
            username=self.payload["username"]
        )

        response = self.register()

        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.data)
        self.assertEqual(User.objects.count(), 1)

    def test_case_insensitive_duplicate_username_is_rejected(self):
        User.objects.create_user(
            username=self.payload["username"].upper()
        )

        response = self.register()

        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.data)
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_email_is_rejected(self):
        response = self.register(
            email="invalid-email"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)
        self.assertFalse(User.objects.exists())

    def test_weak_password_is_rejected(self):
        response = self.register(
            password1="12345678",
            password2="12345678",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("password2", response.data)
        self.assertFalse(User.objects.exists())

    def test_mismatched_passwords_are_rejected(self):
        response = self.register(
            password2="Different-password-123!"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("password2", response.data)
        self.assertFalse(User.objects.exists())

    def test_authenticated_user_cannot_register(self):
        existing_user = User.objects.create_user(
            username="existinguser"
        )

        self.client.force_login(existing_user)

        response = self.register()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(User.objects.count(), 1)

        self.assertEqual(
            self.client.session.get(SESSION_KEY),
            str(existing_user.pk),
        )

    def test_registration_without_csrf_is_rejected(self):
        self.get_csrf_token()

        response = self.client.post(
            self.url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.exists())

    def test_registration_rotates_csrf_token(self):
        old_token = self.get_csrf_token()

        old_secret = self.client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        response = self.client.post(
            self.url,
            self.payload,
            format="json",
            HTTP_X_CSRFTOKEN=old_token,
        )

        self.assertEqual(response.status_code, 201)

        new_secret = self.client.cookies[
            settings.CSRF_COOKIE_NAME
        ].value

        self.assertNotEqual(old_secret, new_secret)

        stale_response = self.client.post(
            self.tweet_url,
            {"text": "Stale CSRF token"},
            format="json",
            HTTP_X_CSRFTOKEN=old_token,
        )

        self.assertEqual(stale_response.status_code, 403)

        valid_response = self.client.post(
            self.tweet_url,
            {"text": "Newly registered user tweet"},
            format="json",
            HTTP_X_CSRFTOKEN=response.data["csrf_token"],
        )

        self.assertEqual(valid_response.status_code, 201)

        self.assertTrue(
            Tweet.objects.filter(
                user__username=self.payload["username"]
            ).exists()
        )

    def test_client_cannot_assign_admin_privileges(self):
        response = self.register(
            is_staff=True,
            is_superuser=True,
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(
            username=self.payload["username"]
        )

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)