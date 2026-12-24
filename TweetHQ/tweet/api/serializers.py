from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import NotFound

from ..services import create_tweet, update_tweet
from ..validators import validate_photo_content
from ..models import Tweet

def _service_validation_error(exc):
    errors = getattr(
        exc,
        "message_dict",
        {"non_field_errors": exc.messages},
    )

    if "__all__" in errors:
        errors["non_field_errors"] = errors.pop("__all__")

    return serializers.ValidationError(errors)


class TweetReadSerializer(serializers.ModelSerializer):
    author_id = serializers.IntegerField(
        source="user_id",
        read_only=True,
    )

    username = serializers.CharField(
        source="user.username",
        read_only=True,
    )

    photo_url = serializers.ImageField(
        source="photo",
        read_only=True,
        use_url=True,
    )

    class Meta:
        model = Tweet

        fields = (
            "id",
            "author_id",
            "username",
            "text",
            "photo_url",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

class TweetUploadField(serializers.ImageField):

    def to_internal_value(self, data):
        try:
            validate_photo_content(data)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.messages
            ) from exc

        return super().to_internal_value(data)


class TweetCreateSerializer(serializers.Serializer):
    text = serializers.CharField(
        max_length=240,
        allow_blank=False,
        trim_whitespace=True,
    )

    photo = TweetUploadField(
        required=False,
        allow_null=True,
    )

    def create(self, validated_data):
        try:
            return create_tweet(**validated_data)

        except DjangoValidationError as exc:
            raise serializers.ValidationError(errors) from exc

class TweetUpdateSerializer(serializers.Serializer):
    text = serializers.CharField(
        max_length=240,
        allow_blank=False,
        trim_whitespace=True,
        required=False,
    )

    photo = TweetUploadField(
        required=False,
        allow_null=True,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "Provide at least one field to update."
            )

        return attrs

    def update(self, instance, validated_data):
        try:
            return update_tweet(
                tweet_id=instance.pk,
                **validated_data,
            )

        except DjangoValidationError as exc:
            raise _service_validation_error(exc) from exc

        except Tweet.DoesNotExist as exc:
            raise NotFound("Tweet not found.") from exc