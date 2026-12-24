from django.urls import path

from .views import TweetListCreateAPIView, TweetDetailAPIView


app_name = "tweet_api"

urlpatterns = [
    path(
        "tweets/",
        TweetListCreateAPIView.as_view(),
        name="tweet_list",
    ),
    path(
        "tweets/<int:pk>/",
        TweetDetailAPIView.as_view(),
        name="tweet_detail",
    ),
]