from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

from ..forms import UserRegistrationForm, UsernameChangeForm 
from ..models import Tweet


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        form = AuthenticationForm(
            request=self.context["request"]._request,
            data=attrs,
        )

        if not form.is_valid():
            raise serializers.ValidationError({
                "detail": "Invalid username or password.",
            })

        attrs["user"] = form.get_user()

        return attrs

class RegistrationSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)

    password1 = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    password2 = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        form = UserRegistrationForm(data=attrs)

        if not form.is_valid():
            errors = {
                field: list(messages)
                for field, messages in form.errors.items()
            }

            if "__all__" in errors:
                errors["non_field_errors"] = errors.pop("__all__")

            raise serializers.ValidationError(errors)

        attrs["registration_form"] = form

        return attrs

    def create(self, validated_data):
        form = validated_data["registration_form"]

        try:
            with transaction.atomic():
                return form.save()

        except IntegrityError as exc:
            if get_user_model().objects.filter(
                username=form.cleaned_data["username"]
            ).exists():
                raise serializers.ValidationError({
                    "username": "This username is already in use."
                }) from exc

            raise

class CurrentUserSerializer(serializers.ModelSerializer):
    tweets_count = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()

        fields = (
            "id",
            "username",
            "email",
            "date_joined",
            "tweets_count",
        )

        read_only_fields = fields

    def get_tweets_count(self, user):
        return Tweet.objects.filter(
            user_id=user.pk
        ).count()

class UsernameChangeSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=150,
        trim_whitespace=True,
    )

    def update(self, instance, validated_data):
        user_model = get_user_model()
        username = validated_data["username"]

        try:
            with transaction.atomic():
                user = user_model.objects.select_for_update().get(
                    pk=instance.pk
                )

                form = UsernameChangeForm(
                    data=validated_data,
                    instance=user,
                )

                if not form.is_valid():
                    raise serializers.ValidationError({
                        field: list(messages)
                        for field, messages in form.errors.items()
                    })

                username = form.cleaned_data["username"]

                user = form.save(commit=False)
                user.save(update_fields=["username"])

                return user

        except IntegrityError as exc:
            if user_model.objects.filter(
                username=username
            ).exclude(pk=instance.pk).exists():
                raise serializers.ValidationError({
                    "username": "This username is already in use."
                }) from exc

            raise

class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    new_password1 = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    new_password2 = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    @transaction.atomic
    def update(self, instance, validated_data):
        user = get_user_model().objects.select_for_update().get(
            pk=instance.pk
        )

        form = PasswordChangeForm(
            user=user,
            data=validated_data,
        )

        if not form.is_valid():
            raise serializers.ValidationError({
                field: list(messages)
                for field, messages in form.errors.items()
            })

        user = form.save(commit=False)
        user.save(update_fields=["password"])

        return user