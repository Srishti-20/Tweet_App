from django.contrib.auth.models import User
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from ..models import Tweet


class TweetDetailAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="detailuser"
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Tweet detail test",
        )

        self.url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet.pk},
        )

    def test_anonymous_user_can_retrieve_tweet(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["id"], self.tweet.pk)
        self.assertEqual(response.data["author_id"], self.user.pk)
        self.assertEqual(response.data["username"], self.user.username)
        self.assertEqual(response.data["text"], self.tweet.text)

        self.assertIsNone(response.data["photo_url"])
        self.assertNotIn("results", response.data)

    def test_non_owner_can_retrieve_public_tweet(self):
        another_user = User.objects.create_user(
            username="anotheruser"
        )

        self.client.force_login(another_user)

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["id"], self.tweet.pk)

    def test_nonexistent_tweet_returns_not_found(self):
        url = reverse(
            "tweet_api:tweet_detail",
            kwargs={"pk": self.tweet.pk + 999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_tweet_photo_returns_absolute_url(self):
        Tweet.objects.filter(pk=self.tweet.pk).update(
            photo="photos/example.jpg"
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["photo_url"],
            "http://testserver/media/photos/example.jpg",
        )

    def test_put_is_not_allowed(self):
        self.client.force_login(self.user)

        response = self.client.put(
            self.url,
            {"text": "Modified tweet"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.tweet.refresh_from_db()

        self.assertEqual(
            self.tweet.text,
            "Tweet detail test",
        )