from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Tweet


class TweetModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="TestPassword123!"
        )

    def test_create_tweet(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="Hello World"
        )

        self.assertEqual(tweet.text, "Hello World")
        self.assertEqual(tweet.user, self.user)

    def test_tweet_string_representation(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="Hello World"
        )

        self.assertEqual(str(tweet), "testuser - Hello World")

    def test_delete_user_cascades_to_tweets(self):
        Tweet.objects.create(
            user=self.user,
            text="Hello World"
        )

        self.user.delete()

        self.assertEqual(Tweet.objects.count(), 0)