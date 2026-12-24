from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase

from ..api.serializers import TweetReadSerializer
from ..models import Tweet


class TweetReadSerializerTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="serializeruser",
            email="private@example.com",
        )

        self.tweet = Tweet.objects.create(
            user=self.user,
            text="Serializer test tweet",
        )

    def test_serializer_returns_public_fields(self):
        data = TweetReadSerializer(self.tweet).data

        self.assertEqual(
            set(data.keys()),
            {
                "id",
                "author_id",
                "username",
                "text",
                "photo_url",
                "created_at",
                "updated_at",
            },
        )

        self.assertEqual(data["id"], self.tweet.pk)
        self.assertEqual(data["author_id"], self.user.pk)
        self.assertEqual(data["username"], self.user.username)
        self.assertEqual(data["text"], self.tweet.text)

    def test_missing_photo_returns_null(self):
        data = TweetReadSerializer(self.tweet).data

        self.assertIsNone(data["photo_url"])

    def test_photo_returns_absolute_url(self):
        self.tweet.photo.name = "photos/example.jpg"

        request = RequestFactory().get("/api/v1/tweets/")

        data = TweetReadSerializer(
            self.tweet,
            context={"request": request},
        ).data

        self.assertEqual(
            data["photo_url"],
            "http://testserver/media/photos/example.jpg",
        )

    def test_all_fields_are_read_only(self):
        serializer = TweetReadSerializer()

        self.assertTrue(
            all(
                field.read_only
                for field in serializer.fields.values()
            )
        )