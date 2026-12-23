from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from ..models import Tweet


class SearchAPITests(TestCase):

    @classmethod
    def setUpTestData(cls):
        user = User.objects.create_user(username="developer")
        other = User.objects.create_user(username="backend_user")

        Tweet.objects.bulk_create([
            Tweet(user=user, text=f"Django tutorial {i}")
            for i in range(12)
        ])

        Tweet.objects.create(
            user=other,
            text="Learning Python"
        )

    def test_search_by_text_limits_results(self):
        response = self.client.get(
            reverse("tweet_search_api"),
            {"q": "DJANGO"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(len(data["results"]), 10)
        self.assertTrue(data["has_more"])

        self.assertEqual(
            set(data["results"][0]),
            {"id", "text", "username", "url"}
        )

        self.assertEqual(
            data["results"][0]["url"],
            reverse(
                "tweet_detail",
                args=[data["results"][0]["id"]]
            )
        )

    def test_search_by_username(self):
        response = self.client.get(
            reverse("tweet_search_api"),
            {"q": "backend"}
        )

        data = response.json()

        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(
            data["results"][0]["username"],
            "backend_user"
        )
        self.assertFalse(data["has_more"])

    def test_search_with_no_results(self):
        response = self.client.get(
            reverse("tweet_search_api"),
            {"q": "nonexistent"}
        )

        self.assertEqual(response.json()["results"], [])

    def test_short_queries_return_empty_results(self):
        for query in ["", " ", "d"]:
            with self.subTest(query=query):
                response = self.client.get(
                    reverse("tweet_search_api"),
                    {"q": query}
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["results"], [])

    def test_long_query_is_rejected(self):
        response = self.client.get(
            reverse("tweet_search_api"),
            {"q": "a" * 101}
        )

        self.assertEqual(response.status_code, 400)

    def test_post_method_is_not_allowed(self):
        response = self.client.post(
            reverse("tweet_search_api")
        )

        self.assertEqual(response.status_code, 405)