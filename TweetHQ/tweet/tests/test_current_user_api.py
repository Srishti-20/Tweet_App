from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework.test import APITestCase

from ..models import Tweet


class CurrentUserAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="currentuser",
            email="current@example.com",
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            email="other@example.com",
        )

        self.url = reverse("tweet_api:me")

    def test_user_receives_only_own_account_details(self):
        self.client.force_login(self.user)

        Tweet.objects.create(
            user=self.user,
            text="First tweet",
        )

        Tweet.objects.create(
            user=self.user,
            text="Second tweet",
        )

        Tweet.objects.create(
            user=self.other_user,
            text="Another user's tweet",
        )

        response = self.client.get(
            self.url,
            {"user_id": self.other_user.pk},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            set(response.data.keys()),
            {
                "id",
                "username",
                "email",
                "date_joined",
                "tweets_count",
            },
        )

        self.assertEqual(response.data["id"], self.user.pk)
        self.assertEqual(response.data["username"], self.user.username)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["tweets_count"], 2)

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_user_without_tweets_returns_zero_count(self):
        self.client.force_login(self.user)

        Tweet.objects.create(
            user=self.other_user,
            text="Another user's tweet",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["tweets_count"], 0)

    def test_anonymous_user_cannot_access_account_details(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)
        self.assertNotIn("email", response.data)