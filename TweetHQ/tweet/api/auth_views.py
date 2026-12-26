from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth import login, logout, update_session_auth_hash
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .auth_serializers import LoginSerializer, RegistrationSerializer, CurrentUserSerializer, UsernameChangeSerializer, PasswordChangeSerializer


@never_cache
@require_GET
@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({
        "csrf_token": get_token(request),
    })

@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class LoginAPIView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        login(request._request, user)

        return Response(
            {
                "id": user.pk,
                "username": user.username,
                "csrf_token": get_token(request._request),
            },
            status=status.HTTP_200_OK,
        )

@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request._request)

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )

@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class RegistrationAPIView(generics.GenericAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        if request.user.is_authenticated:
            return Response(
                {"detail": "Log out before registering a new account."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        login(request._request, user)

        return Response(
            {
                "id": user.pk,
                "username": user.username,
                "csrf_token": get_token(request._request),
            },
            status=status.HTTP_201_CREATED,
        )

@method_decorator(never_cache, name="dispatch")
class CurrentUserAPIView(generics.RetrieveAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        user = self.request.user

        self.check_object_permissions(
            self.request,
            user,
        )

        return user

@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class UsernameChangeAPIView(generics.GenericAPIView):
    serializer_class = UsernameChangeSerializer
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        serializer = self.get_serializer(
            instance=request.user,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(
            CurrentUserSerializer(user).data,
            status=status.HTTP_200_OK,
        )

@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class PasswordChangeAPIView(generics.GenericAPIView):
    serializer_class = PasswordChangeSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(
            instance=request.user,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        update_session_auth_hash(
            request._request,
            user,
        )

        return Response(
            {"detail": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )