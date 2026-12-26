from django.urls import path

from .views import TweetListCreateAPIView, TweetDetailAPIView
from .auth_views import csrf_token, LoginAPIView, LogoutAPIView, RegistrationAPIView, CurrentUserAPIView, UsernameChangeAPIView, PasswordChangeAPIView


app_name = "tweet_api"

urlpatterns = [
    path("tweets/", TweetListCreateAPIView.as_view(), name="tweet_list"),
    path("tweets/<int:pk>/", TweetDetailAPIView.as_view(), name="tweet_detail"),
    path("auth/csrf/", csrf_token, name="csrf_token"),
    path("auth/login/", LoginAPIView.as_view(), name="login"),
    path("auth/logout/", LogoutAPIView.as_view(), name="logout"),
    path("auth/register/", RegistrationAPIView.as_view(), name="register"),
    path("auth/me/", CurrentUserAPIView.as_view(), name="me"),
    path("auth/username/", UsernameChangeAPIView.as_view(), name="change_username"),
    path("auth/password/", PasswordChangeAPIView.as_view(), name="change_password"),
]