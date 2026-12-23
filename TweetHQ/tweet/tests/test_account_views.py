from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

class AccountViewTests(TestCase):

    def setUp(self):
        self.old_password = "OldSecurePassword!123"
        self.new_password = "NewSecurePassword!456"

        self.user = User.objects.create_user(
            username="accountuser",
            password=self.old_password
        )

        self.client.force_login(self.user)

    def test_password_change_preserves_session(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_password": "1",
                "old_password": self.old_password,
                "new_password1": self.new_password,
                "new_password2": self.new_password,
            }
        )

        self.assertRedirects(response, reverse("account"))

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.new_password)
        )

        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(self.user.pk)
        )

    def test_invalid_password_change_preserves_errors(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_password": "1",
                "old_password": "IncorrectPassword",
                "new_password1": self.new_password,
                "new_password2": self.new_password,
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "old_password",
            response.context["password_form"].errors
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.old_password)
        )

    def test_valid_username_change(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "updateduser",
            }
        )

        self.assertRedirects(response, reverse("account"))

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "updateduser")

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user(username="existinguser")

        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "existinguser",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "accountuser")

    def test_empty_username_is_rejected(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "accountuser")

    def test_invalid_username_is_rejected(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "invalid username!",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "accountuser")

    def test_unchanged_username_is_accepted(self):
        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "accountuser",
            }
        )

        self.assertRedirects(response, reverse("account"))

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "accountuser")

    def test_guest_account_shows_login_and_register(self):
        self.client.logout()

        response = self.client.get(reverse("account"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "account_guest.html")

        self.assertContains(
            response,
            f'href="{reverse("login")}"'
        )

        self.assertContains(
            response,
            f'href="{reverse("register")}"'
        )

        self.assertNotContains(
            response,
            f'href="{reverse("tweet_create")}"'
        )

    def test_authenticated_account_shows_logout(self):
        response = self.client.get(reverse("account"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "account.html")

        self.assertContains(
            response,
            f'action="{reverse("logout")}"'
        )

        self.assertContains(
            response,
            f'href="{reverse("tweet_create")}"'
        )

    def test_guest_cannot_modify_account(self):
        self.client.logout()

        response = self.client.post(
            reverse("account"),
            {
                "change_username": "1",
                "username": "unauthorized_user",
            }
        )

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False
        )

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "accountuser")