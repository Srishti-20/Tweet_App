from django.shortcuts import render, redirect
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages

from ..models import Tweet
from ..forms import UserRegistrationForm, UsernameChangeForm

# User Resgister
def register(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("tweet_list")
    else:
        form = UserRegistrationForm()

    return render(request, "registration/register.html", {
        "form": form
    })

# user account details
def account_view(request):
    if not request.user.is_authenticated:
        if request.method not in ("GET", "HEAD"):
            return redirect("login")

        return render(request, "account_guest.html")

    tweets_count = Tweet.objects.filter(
        user=request.user
    ).count()

    password_form = PasswordChangeForm(request.user)

    if request.method == "POST":

        # Handle username change
        if "change_username" in request.POST:
            username_form = UsernameChangeForm(
                request.POST,
                instance=request.user
            )

            if username_form.is_valid():
                username_form.save()

                messages.success(
                    request,
                    "Username changed successfully."
                )

                return redirect("account")

            else:
                request.user.refresh_from_db()

                for errors in username_form.errors.values():
                    for error in errors:
                        messages.error(request, error)

        # Handle password change
        elif "change_password" in request.POST:
            password_form = PasswordChangeForm(
                request.user,
                request.POST
            )

            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)

                messages.success(request, "Password changed successfully.")
                return redirect("account")

            messages.error(request, "Please correct the errors below.")

    return render(request, "account.html", {
        "username": request.user.username,
        "tweets_count": tweets_count,
        "password_form": password_form,
    })