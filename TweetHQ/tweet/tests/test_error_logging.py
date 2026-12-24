import json
import logging

from io import StringIO

from django.test import Client, SimpleTestCase, override_settings
from django.urls import path

from TweetHQ.log_formatters import JSONFormatter


def failing_view(request):
    raise RuntimeError("Private diagnostic detail")


# Test-only URL configuration.
urlpatterns = [
    path("test-error/", failing_view, name="test_error"),
]


@override_settings(
    ROOT_URLCONF=__name__,
    DEBUG=False,
    DEBUG_PROPAGATE_EXCEPTIONS=False,
)
class StructuredErrorLoggingTests(SimpleTestCase):

    def setUp(self):
        self.client = Client(raise_request_exception=False)
        self.output = StringIO()

        handler = logging.StreamHandler(self.output)
        handler.setFormatter(JSONFormatter())

        self.addCleanup(handler.close)

        for name in ("django.request", "tweet.requests"):
            logger = logging.getLogger(name)
            logger.addHandler(handler)

            self.addCleanup(
                logger.removeHandler,
                handler,
            )

    def get_events(self):
        records = [
            json.loads(line)
            for line in self.output.getvalue().splitlines()
        ]

        return {
            record["event"]: record
            for record in records
            if "event" in record
        }

    def test_unexpected_exception_logs_structured_error(self):
        response = self.client.get("/test-error/")

        self.assertEqual(response.status_code, 500)

        error = self.get_events()["request.failed"]

        self.assertEqual(error["level"], "ERROR")
        self.assertEqual(error["status_code"], 500)
        self.assertEqual(error["exception_type"], "RuntimeError")

        self.assertTrue(error["stack_trace"])

    def test_internal_exception_details_are_not_exposed(self):
        response = self.client.get("/test-error/")

        self.assertNotContains(
            response,
            "Private diagnostic detail",
            status_code=500,
        )

        self.assertNotIn(
            "Private diagnostic detail",
            self.output.getvalue(),
        )

    def test_error_logs_share_request_id(self):
        response = self.client.get("/test-error/")

        events = self.get_events()
        request_id = response["X-Request-ID"]

        self.assertEqual(
            events["request.failed"]["request_id"],
            request_id,
        )

        self.assertEqual(
            events["request.completed"]["request_id"],
            request_id,
        )

        self.assertEqual(
            events["request.completed"]["level"],
            "ERROR",
        )

    def test_not_found_logs_warning(self):
        response = self.client.get("/missing-test-page/")

        self.assertEqual(response.status_code, 404)

        error = self.get_events()["request.failed"]

        self.assertEqual(error["level"], "WARNING")
        self.assertEqual(error["status_code"], 404)
        self.assertNotIn("exception_type", error)