import json

from django.contrib.auth.models import User
from django.db import transaction
from django.test import TestCase

from TweetHQ.log_formatters import JSONFormatter

from ..models import Tweet
from ..services import create_tweet, update_tweet, delete_tweet


class TweetServiceLoggingTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="logginguser"
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Original tweet",
        )

    def assert_event(self, logs, event, tweet_id):
        self.assertEqual(len(logs.records), 1)

        payload = json.loads(
            JSONFormatter().format(logs.records[0])
        )

        self.assertEqual(payload["event"], event)
        self.assertEqual(payload["tweet_id"], tweet_id)
        self.assertEqual(payload["level"], "INFO")
        self.assertEqual(payload["logger"], "tweet.services")

    def test_create_tweet_logs_event(self):
        with self.assertLogs("tweet.services", level="INFO") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                tweet = create_tweet(
                    user=self.user,
                    text="New tweet",
                )

                self.assertEqual(len(logs.records), 0)

        self.assert_event(logs, "tweet.created", tweet.pk)

    def test_update_tweet_logs_event(self):
        with self.assertLogs("tweet.services", level="INFO") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                update_tweet(
                    user=self.user,
                    tweet_id=self.tweet.pk,
                    text="Updated tweet",
                )

                self.assertEqual(len(logs.records), 0)

        self.assert_event(logs, "tweet.updated", self.tweet.pk)

    def test_delete_tweet_logs_event(self):
        tweet_id = self.tweet.pk

        with self.assertLogs("tweet.services", level="INFO") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                delete_tweet(
                    user=self.user,
                    tweet_id=tweet_id,
                )

                self.assertEqual(len(logs.records), 0)

        self.assert_event(logs, "tweet.deleted", tweet_id)

    def test_rollback_does_not_log_success(self):
        with self.assertNoLogs("tweet.services", level="INFO"):
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(RuntimeError):
                    with transaction.atomic():
                        create_tweet(
                            user=self.user,
                            text="Rollback tweet",
                        )

                        raise RuntimeError("Rollback test")

        self.assertFalse(
            Tweet.objects.filter(
                text="Rollback tweet"
            ).exists()
        )