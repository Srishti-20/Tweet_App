from django.urls import path
from .views import pages, tweets, accounts, search_api

urlpatterns = [
    path('', tweets.tweet_list, name='tweet_list'),
    path('about/', pages.about, name='about'),
    path('contact/', pages.contact, name='contact'),

    path('create', tweets.tweet_create, name='tweet_create'),
    path('<int:tweet_id>/edit/', tweets.tweet_edit, name='tweet_edit'),
    path('<int:tweet_id>/delete/', tweets.tweet_delete, name='tweet_delete'),
    path('<int:tweet_id>/', tweets.tweet_detail, name='tweet_detail'),
    path('api/search/', search_api.search_tweets, name='tweet_search_api'),

    path('register/', accounts.register, name='register'),
    path('account/', accounts.account_view, name='account'),
]