from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from ..models import Tweet

class TweetViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            username="owner"
        )

        cls.other_user = User.objects.create_user(
            username="other_user"
        )

        cls.tweet = Tweet.objects.create(
            user=cls.owner,
            text="Original tweet"
        )

    def test_anonymous_user_cannot_create_tweet(self):
        response = self.client.post(
            reverse("tweet_create"),
            {"text": "Unauthorized tweet"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Tweet.objects.count(), 1)

    def test_authenticated_user_can_create_tweet(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("tweet_create"),
            {"text": "New tweet"}
        )

        self.assertRedirects(
            response,
            reverse("tweet_list"),
            fetch_redirect_response=False
        )

        self.assertTrue(
            Tweet.objects.filter(
                user=self.owner,
                text="New tweet"
            ).exists()
        )

    def test_user_cannot_edit_another_users_tweet(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse("tweet_edit", args=[self.tweet.pk]),
            {"text": "Unauthorized edit"}
        )

        self.assertEqual(response.status_code, 404)

        self.tweet.refresh_from_db()
        self.assertEqual(self.tweet.text, "Original tweet")

    def test_user_cannot_delete_another_users_tweet(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse("tweet_delete", args=[self.tweet.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Tweet.objects.filter(pk=self.tweet.pk).exists()
        )

    def test_user_registration(self):
        password = "Example!TestSecure9078"

        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": password,
                "password2": password,
            }
        )

        self.assertRedirects(
            response,
            reverse("tweet_list"),
            fetch_redirect_response=False
        )

        user = User.objects.get(username="newuser")

        self.assertTrue(user.check_password(password))

        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(user.pk)
        )

    def test_registration_rejects_duplicate_username(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": self.owner.username,
                "email": "newuser@example.com",
                "password1": "SecureExample!123",
                "password2": "SecureExample!123",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "username",
            response.context["form"].errors
        )

        self.assertEqual(User.objects.count(), 2)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "SecureExample!123",
                "password2": "DifferentExample!456",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "password2",
            response.context["form"].errors
        )

        self.assertFalse(
            User.objects.filter(username="newuser").exists()
        )

    def test_owner_can_delete_tweet(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("tweet_delete", args=[self.tweet.pk])
        )

        self.assertRedirects(
            response,
            reverse("tweet_list")
        )

        self.assertFalse(
            Tweet.objects.filter(pk=self.tweet.pk).exists()
        )

    def test_get_delete_confirmation_does_not_delete_tweet(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("tweet_delete", args=[self.tweet.pk])
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Tweet.objects.filter(pk=self.tweet.pk).exists()
        )

class TweetPaginationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        user = User.objects.create_user(
            username="paginationuser"
        )

        Tweet.objects.bulk_create([
            Tweet(user=user, text=f"Tweet {i}")
            for i in range(45)
        ])

    def test_first_page_contains_twenty_tweets(self):
        response = self.client.get(reverse("tweet_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["tweets"]), 20)
        self.assertEqual(
            response.context["page_obj"].paginator.num_pages,
            3
        )

    def test_second_page_contains_twenty_tweets(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"page": 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["tweets"]), 20)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_last_page_contains_remaining_tweets(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"page": 3}
        )

        self.assertEqual(len(response.context["tweets"]), 5)

    def test_invalid_page_returns_first_page(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"page": "invalid"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)

class TweetSearchPaginationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        user = User.objects.create_user(
            username="searchuser"
        )

        Tweet.objects.bulk_create([
            Tweet(user=user, text=f"Django guide {i}")
            for i in range(25)
        ] + [
            Tweet(user=user, text=f"Python guide {i}")
            for i in range(6)
        ])

    def test_search_returns_paginated_results(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"q": "Django guide"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["tweets"]), 20)
        self.assertEqual(
            response.context["page_obj"].paginator.count,
            25
        )

        self.assertContains(
            response,
            "q=Django+guide&amp;page=2"
        )

    def test_search_second_page_preserves_filter(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"q": "Django", "page": 2}
        )

        tweets = response.context["tweets"]

        self.assertEqual(len(tweets), 5)

        for tweet in tweets:
            self.assertIn("Django", tweet.text)

    def test_search_with_no_matching_results(self):
        response = self.client.get(
            reverse("tweet_list"),
            {"q": "nonexistent"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["tweets"]), 0)