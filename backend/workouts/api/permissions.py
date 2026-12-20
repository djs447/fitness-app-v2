from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from workouts.models import Workout


class IsOwnerOrReadOnly(BasePermission):
    """Lets anyone who can see a Workout read it, and only its owner change it."""

    message = "Only the owner can change this Workout."

    def has_object_permission(self, request: Request, view: APIView, obj: Workout) -> bool:
        """Allow reads, and writes only by the owner.

        The view's queryset has already hidden Workouts the viewer may not see.

        Args:
            request: The incoming request.
            view: The calling view.
            obj: The Workout asked for.

        Returns:
            Whether the request may go ahead.
        """
        return request.method in SAFE_METHODS or obj.owner_id == request.user.pk
