from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsTweetOwnerOrReadOnly(BasePermission):
    message = "Only the tweet owner can modify this tweet."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        return obj.user_id == request.user.pk