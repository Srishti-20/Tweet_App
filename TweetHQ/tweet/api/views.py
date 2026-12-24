from rest_framework import generics, status
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    SAFE_METHODS,
    IsAuthenticatedOrReadOnly
)
from rest_framework.response import Response
from rest_framework.exceptions import NotFound

from ..models import Tweet
from ..services import delete_tweet
from .permissions import IsTweetOwnerOrReadOnly
from ..queries import get_tweets
from .serializers import (
    TweetReadSerializer,
    TweetCreateSerializer,
    TweetUpdateSerializer
)
from .pagination import TweetPagination

class TweetListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = TweetPagination

    def get_queryset(self):
        return get_tweets()

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]

        return super().get_permissions()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return TweetCreateSerializer

        return TweetReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        tweet = serializer.save(user=request.user)

        response_serializer = TweetReadSerializer(
            tweet,
            context=self.get_serializer_context(),
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )

class TweetDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [
        IsAuthenticatedOrReadOnly,
        IsTweetOwnerOrReadOnly,
    ]

    http_method_names = [
        "get",
        "patch",
        "delete",
        "head",
        "options",
    ]

    def get_queryset(self):
        return get_tweets()

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return TweetUpdateSerializer

        return TweetReadSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)

        tweet = self.get_object()

        serializer = self.get_serializer(
            tweet,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        updated_tweet = serializer.save(user=request.user)

        response_serializer = TweetReadSerializer(
            updated_tweet,
            context=self.get_serializer_context(),
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )

    def perform_destroy(self, instance):
        try:
            delete_tweet(
                user=self.request.user,
                tweet_id=instance.pk,
            )

        except Tweet.DoesNotExist as exc:
            raise NotFound("Tweet not found.") from exc