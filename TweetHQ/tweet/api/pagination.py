from rest_framework.pagination import PageNumberPagination


class TweetPagination(PageNumberPagination):
    page_size = 20