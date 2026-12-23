from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.core.paginator import Paginator

from ..models import Tweet
from ..forms import TweetForm
from ..queries import get_tweets
from ..services import (
    create_tweet,
    update_tweet,
    delete_tweet,
)

TWEETS_PER_PAGE = 20

# list all tweets
def tweet_list(request):
    query = request.GET.get("q", "").strip()

    paginator = Paginator(
        get_tweets(query),
        TWEETS_PER_PAGE
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(request, "tweet_list.html", {
        "tweets": page_obj.object_list,
        "page_obj": page_obj,
        "query": query,
    })
    
def tweet_detail(request, tweet_id):
    tweet = get_object_or_404(
        Tweet.objects.select_related("user"),
        pk=tweet_id
    )

    return render(request, "tweet_detail.html", {
        "tweet": tweet
    })

@login_required
# create tweets
def tweet_create(request):
    if request.method == "POST":
        form = TweetForm(request.POST, request.FILES)

        if form.is_valid():
            create_tweet(
                user=request.user,
                text=form.cleaned_data["text"],
                photo=form.cleaned_data["photo"]
            )

            return redirect("tweet_list")
    else:
        form = TweetForm()

    return render(request, "tweet_form.html", {
        "form": form
    })

@login_required
# edit your tweet
def tweet_edit(request, tweet_id):
    tweet = get_object_or_404(
        Tweet,
        pk=tweet_id,
        user=request.user
    )

    if request.method == "POST":
        form = TweetForm(
            request.POST,
            request.FILES,
            instance=tweet
        )

        if form.is_valid():
            changes = {
                "text": form.cleaned_data["text"]
            }

            if "photo" in form.changed_data:
                changes["photo"] = (
                    form.cleaned_data["photo"] or None
                )

            try:
                update_tweet(
                    user=request.user,
                    tweet_id=tweet_id,
                    **changes
                )
            except Tweet.DoesNotExist as exc:
                raise Http404("Tweet not found") from exc

            return redirect("tweet_list")
    else:
        form = TweetForm(instance=tweet)

    return render(request, "tweet_form.html", {
        "form": form
    })

@login_required
# Delete your tweet 
def tweet_delete(request, tweet_id):
    if request.method == "POST":
        try:
            delete_tweet(
                user=request.user,
                tweet_id=tweet_id
            )
        except Tweet.DoesNotExist as exc:
            raise Http404("Tweet not found") from exc

        return redirect("tweet_list")

    tweet = get_object_or_404(
        Tweet,
        pk=tweet_id,
        user=request.user
    )

    return render(request, "tweet_confirm_delete.html", {
        "tweet": tweet
    })
