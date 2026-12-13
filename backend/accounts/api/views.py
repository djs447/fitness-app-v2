from typing import cast

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import CurrentUserSerializer


class CurrentUserView(APIView):
    """Returns the signed-in User. Visitors are refused by the default permission."""

    @extend_schema(responses=CurrentUserSerializer)
    def get(self, request: Request) -> Response:
        """Return the signed-in User's own account.

        Args:
            request: The incoming request, carrying the session's User.

        Returns:
            The User's id and Username.
        """
        # IsAuthenticated, the default permission, has already refused visitors,
        # so the request's User is never anonymous here.
        user = cast(User, request.user)
        return Response(CurrentUserSerializer(user).data)


@method_decorator(ensure_csrf_cookie, name="get")
class CsrfCookieView(APIView):
    """Sets the CSRF cookie so the SPA can send X-CSRFToken on unsafe requests."""

    # Open to visitors: sign-in and sign-up themselves need the cookie (ADR-0001).
    permission_classes = (AllowAny,)

    @extend_schema(responses={status.HTTP_204_NO_CONTENT: None})
    def get(self, request: Request) -> Response:
        """Respond with no body; the decorator attaches the CSRF cookie.

        Args:
            request: The incoming request.

        Returns:
            An empty 204 response.
        """
        return Response(status=status.HTTP_204_NO_CONTENT)
