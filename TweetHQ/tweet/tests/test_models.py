from django.test import TestCase
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction

from ..models import Tweet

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

class TweetDatabaseConstraintTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="constraintuser"
        )

    def test_database_accepts_240_characters(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="a" * 240
        )

        self.assertEqual(len(tweet.text), 240)

    def test_database_rejects_241_characters(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Tweet.objects.create(
                    user=self.user,
                    text="a" * 241
                )

        self.assertEqual(Tweet.objects.count(), 0)

    def test_database_rejects_empty_text(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Tweet.objects.create(
                    user=self.user,
                    text=""
                )

    def test_database_rejects_whitespace_only_text(self):
        for text in ["   ", "\t", "\n", " \t\n "]:
            with self.subTest(text=text):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        Tweet.objects.create(
                            user=self.user,
                            text=text
                        )