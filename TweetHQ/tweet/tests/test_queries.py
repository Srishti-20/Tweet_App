from django.test import TestCase
from django.contrib.auth.models import User

from ..models import Tweet
from ..queries import get_tweets

class TweetQueryTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        user = User.objects.create_user(username="developer")

        cls.first_tweet = Tweet.objects.create(
            user=user,
            text="Learning Python"
        )

        cls.second_tweet = Tweet.objects.create(
            user=user,
            text="Learning Django"
        )

    def test_get_all_tweets(self):
        self.assertEqual(get_tweets().count(), 2)

    def test_search_tweets_by_text(self):
        self.assertQuerySetEqual(
            get_tweets("python"),
            [self.first_tweet]
        )

    def test_search_tweets_by_username(self):
        self.assertEqual(
            get_tweets("developer").count(), 2
        )

    def test_search_with_no_matching_results(self):
        self.assertFalse(
            get_tweets("nonexistent").exists()
        )

    def test_empty_search_returns_all_tweets(self):
        self.assertEqual(get_tweets("").count(), 2)

    def test_list_tweets_with_authors_uses_one_query(self):
        with self.assertNumQueries(1):
            results = [
                (tweet.text, tweet.user.username)
                for tweet in get_tweets()
            ]

        self.assertEqual(len(results), 2)

    def test_search_tweets_with_authors_uses_one_query(self):
        with self.assertNumQueries(1):
            results = [
                (tweet.text, tweet.user.username)
                for tweet in get_tweets("learning")
            ]

        self.assertEqual(len(results), 2)

    def test_tweets_have_deterministic_ordering(self):
        Tweet.objects.filter(
            pk__in=[
                self.first_tweet.pk,
                self.second_tweet.pk
            ]
        ).update(
            created_at=self.first_tweet.created_at
        )

        self.assertEqual(
            list(get_tweets()),
            [self.second_tweet, self.first_tweet]
        )