from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.urls import reverse

from ..queries import get_tweets


MIN_SEARCH_LENGTH = 2
MAX_SEARCH_LENGTH = 100
SEARCH_LIMIT = 10


@require_GET
def search_tweets(request):
    query = request.GET.get("q", "").strip()

    if len(query) > MAX_SEARCH_LENGTH:
        return JsonResponse({
            "error": "Search query is too long."
        }, status=400)

    if len(query) < MIN_SEARCH_LENGTH:
        return JsonResponse({
            "query": query,
            "results": [],
            "has_more": False,
        })

    rows = list(
        get_tweets(query).values(
            "id",
            "text",
            "user__username"
        )[:SEARCH_LIMIT + 1]
    )

    results = [
        {
            "id": row["id"],
            "text": row["text"],
            "username": row["user__username"],
            "url": reverse(
                "tweet_detail",
                args=[row["id"]]
            ),
        }
        for row in rows[:SEARCH_LIMIT]
    ]

    return JsonResponse({
        "query": query,
        "results": results,
        "has_more": len(rows) > SEARCH_LIMIT,
    })