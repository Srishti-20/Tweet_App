import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.test import override_settings
from django.urls import reverse

from TweetHQ.log_formatters import JSONFormatter
from TweetHQ.middleware import RequestLoggingMiddleware
from TweetHQ.request_context import get_request_id


@override_settings(SLOW_REQUEST_THRESHOLD_MS=500)
class RequestLoggingMiddlewareTests(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.middleware = RequestLoggingMiddleware(
            lambda request: HttpResponse("OK")
        )

    def test_request_id_matches_response_header(self):
        request = self.factory.get(
            "/tweet/",
            HTTP_X_REQUEST_ID="client-supplied-id",
        )

        with self.assertLogs("tweet.requests", level="INFO") as logs:
            response = self.middleware(request)

        payload = json.loads(
            JSONFormatter().format(logs.records[0])
        )

        self.assertEqual(
            response["X-Request-ID"],
            payload["request_id"],
        )

        self.assertNotEqual(
            response["X-Request-ID"],
            "client-supplied-id",
        )

        self.assertIsNone(get_request_id())

    def test_separate_requests_have_unique_ids(self):
        with self.assertLogs("tweet.requests", level="INFO"):
            first = self.middleware(
                self.factory.get("/tweet/")
            )

            second = self.middleware(
                self.factory.get("/tweet/")
            )

        self.assertNotEqual(
            first["X-Request-ID"],
            second["X-Request-ID"],
        )

        self.assertIsNone(get_request_id())

    def test_context_resets_on_exception(self):
        def failing_view(request):
            self.assertIsNotNone(get_request_id())
            raise RuntimeError("Test exception")

        middleware = RequestLoggingMiddleware(failing_view)

        with self.assertRaises(RuntimeError):
            middleware(self.factory.get("/tweet/"))

        self.assertIsNone(get_request_id())

    @patch(
        "TweetHQ.middleware.perf_counter",
        side_effect=[1.0, 1.125],
    )
    def test_normal_request_latency(self, mock_timer):
        with self.assertLogs("tweet.requests", level="INFO") as logs:
            self.middleware(self.factory.get("/tweet/"))

        payload = json.loads(
            JSONFormatter().format(logs.records[0])
        )

        self.assertEqual(payload["duration_ms"], 125.0)
        self.assertFalse(payload["slow_request"])
        self.assertEqual(payload["level"], "INFO")

    @patch(
        "TweetHQ.middleware.perf_counter",
        side_effect=[1.0, 1.5],
    )
    def test_slow_request_logs_warning(self, mock_timer):
        with self.assertLogs("tweet.requests", level="WARNING") as logs:
            self.middleware(self.factory.get("/tweet/"))

        payload = json.loads(
            JSONFormatter().format(logs.records[0])
        )

        self.assertEqual(payload["duration_ms"], 500.0)
        self.assertTrue(payload["slow_request"])
        self.assertEqual(payload["level"], "WARNING")


class RequestCorrelationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="correlationuser"
        )

        self.client.force_login(self.user)

    def test_service_and_request_logs_share_request_id(self):
        with self.assertLogs("tweet", level="INFO") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("tweet_create"),
                    {"text": "Correlation test tweet"},
                )

        self.assertEqual(response.status_code, 302)

        payloads = [
            json.loads(JSONFormatter().format(record))
            for record in logs.records
        ]

        events = {
            payload["event"]: payload
            for payload in payloads
            if "event" in payload
        }

        request_id = response["X-Request-ID"]

        self.assertEqual(
            events["tweet.created"]["request_id"],
            request_id,
        )

        self.assertEqual(
            events["request.completed"]["request_id"],
            request_id,
        )