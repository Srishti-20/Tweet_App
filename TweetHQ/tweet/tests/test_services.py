from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from ..models import Tweet
from ..services import (
    create_tweet,
    update_tweet,
    delete_tweet,
)

class TweetServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="serviceuser"
        )

    def test_create_tweet_service(self):
        tweet = create_tweet(
            user=self.user,
            text="Created through service"
        )

        self.assertEqual(tweet.user, self.user)
        self.assertEqual(tweet.text, "Created through service")
        self.assertTrue(
            Tweet.objects.filter(pk=tweet.pk).exists()
        )

    def test_create_tweet_rejects_empty_text(self):
        with self.assertRaises(ValidationError):
            create_tweet(user=self.user, text="")

        self.assertEqual(Tweet.objects.count(), 0)

    def test_create_tweet_rejects_long_text(self):
        with self.assertRaises(ValidationError):
            create_tweet(
                user=self.user,
                text="a" * 241
            )

        self.assertEqual(Tweet.objects.count(), 0)

    def test_update_tweet_service(self):
        tweet = create_tweet(
            user=self.user,
            text="Original text"
        )

        update_tweet(
            user=self.user,
            tweet_id=tweet.pk,
            text="Updated text"
        )

        tweet.refresh_from_db()
        self.assertEqual(tweet.text, "Updated text")

    def test_update_tweet_rejects_non_owner(self):
        other_user = User.objects.create_user(
            username="anotheruser"
        )

        tweet = create_tweet(
            user=self.user,
            text="Original text"
        )

        with self.assertRaises(Tweet.DoesNotExist):
            update_tweet(
                user=other_user,
                tweet_id=tweet.pk,
                text="Unauthorized edit"
            )

        tweet.refresh_from_db()
        self.assertEqual(tweet.text, "Original text")

    def test_update_tweet_rejects_long_text(self):
        tweet = create_tweet(
            user=self.user,
            text="Original text"
        )

        with self.assertRaises(ValidationError):
            update_tweet(
                user=self.user,
                tweet_id=tweet.pk,
                text="a" * 241
            )

        tweet.refresh_from_db()
        self.assertEqual(tweet.text, "Original text")

    def test_update_tweet_preserves_existing_photo(self):
        tweet = Tweet.objects.create(
            user=self.user,
            text="Original text",
            photo="photos/example.jpg"
        )

        update_tweet(
            user=self.user,
            tweet_id=tweet.pk,
            text="Updated text"
        )

        tweet.refresh_from_db()
        self.assertEqual(
            tweet.photo.name,
            "photos/example.jpg"
        )

    def test_delete_tweet_service(self):
        tweet = create_tweet(
            user=self.user,
            text="Tweet to delete"
        )

        delete_tweet(
            user=self.user,
            tweet_id=tweet.pk
        )

        self.assertFalse(
            Tweet.objects.filter(pk=tweet.pk).exists()
        )

    def test_delete_tweet_rejects_non_owner(self):
        other_user = User.objects.create_user(
            username="anotheruser"
        )

        tweet = create_tweet(
            user=self.user,
            text="Protected tweet"
        )

        with self.assertRaises(Tweet.DoesNotExist):
            delete_tweet(
                user=other_user,
                tweet_id=tweet.pk
            )

        self.assertTrue(
            Tweet.objects.filter(pk=tweet.pk).exists()
        )
        
    def test_create_tweet_rejects_whitespace_only_text(self):
        with self.assertRaises(ValidationError):
            create_tweet(
                user=self.user,
                text="   "
            )

        self.assertEqual(Tweet.objects.count(), 0)