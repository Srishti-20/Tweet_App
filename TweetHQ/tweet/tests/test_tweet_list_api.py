from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from ..models import Tweet


class TweetListAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="apiuser"
        )

        self.url = reverse("tweet_api:tweet_list")

    def test_anonymous_user_can_list_tweets(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="Public API tweet",
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 1)

        result = response.data["results"][0]

        self.assertEqual(result["id"], tweet.pk)
        self.assertEqual(result["username"], self.user.username)
        self.assertEqual(result["text"], tweet.text)

    def test_empty_tweet_list(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])
        self.assertIsNone(response.data["next"])
        self.assertIsNone(response.data["previous"])

    def test_tweet_pagination_and_ordering(self):
        tweets = Tweet.objects.bulk_create([
            Tweet(
                user=self.user,
                text=f"Tweet {i}",
            )
            for i in range(21)
        ])

        # Force identical timestamps to verify ID-based ordering.
        Tweet.objects.filter(user=self.user).update(
            created_at=timezone.now()
        )

        expected_ids = sorted(
            [tweet.pk for tweet in tweets],
            reverse=True,
        )

        first_page = self.client.get(self.url)

        second_page = self.client.get(
            self.url,
            {"page": 2},
        )

        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(second_page.status_code, 200)

        self.assertEqual(first_page.data["count"], 21)

        self.assertEqual(len(first_page.data["results"]), 20)
        self.assertEqual(len(second_page.data["results"]), 1)

        self.assertIsNotNone(first_page.data["next"])
        self.assertIsNone(second_page.data["next"])
        self.assertIsNotNone(second_page.data["previous"])

        actual_ids = [
            tweet["id"]
            for tweet in (
                first_page.data["results"]
                + second_page.data["results"]
            )
        ]

        self.assertEqual(actual_ids, expected_ids)

    def test_invalid_page_returns_not_found(self):
        response = self.client.get(
            self.url,
            {"page": 999},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_anonymous_user_cannot_create_tweet(self):
        response = self.client.post(
            self.url,
            {"text": "Unauthorized tweet"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(Tweet.objects.exists())