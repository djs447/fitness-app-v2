from typing import cast

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.constants import SignInErrorCode
from accounts.models import User
from accounts.serializers import (
    CurrentUserSerializer,
    SettingsSerializer,
    SignInErrorSerializer,
    SignInSerializer,
)
from accounts.sign_in_limits import (
    clear_failed_sign_ins,
    client_ip,
    record_failed_sign_in,
    sign_in_retry_after,
)


class CurrentUserView(APIView):
    """Returns the signed-in User. Visitors are refused by the default permission."""

    @extend_schema(responses=CurrentUserSerializer)
    def get(self, request: Request) -> Response:
        """Return the signed-in User's own account.

        Args:
            request: The incoming request, carrying the session's User.

        Returns:
            The User's account and preferences.
        """
        # IsAuthenticated, the default permission, has already refused visitors,
        # so the request's User is never anonymous here.
        user = cast(User, request.user)
        return Response(CurrentUserSerializer(user).data)


class SettingsView(generics.RetrieveUpdateAPIView[User]):
    """Reads and changes the signed-in User's own Settings."""

    serializer_class = SettingsSerializer
    # Settings send only what changed.
    http_method_names = ("get", "patch", "head", "options")

    def get_object(self) -> User:
        """Return the signed-in User, the only one whose Settings this serves.

        Returns:
            The request's User.
        """
        return cast(User, self.request.user)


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


# DRF checks CSRF only for signed-in sessions. Sign-in must check it for visitors
# too, or another site could sign a browser into an attacker's account.
@method_decorator(csrf_protect, name="dispatch")
class SignInView(APIView):
    """Starts a session for a User's Username or Email and password (FR-AUTH-003)."""

    permission_classes = (AllowAny,)

    @extend_schema(
        request=SignInSerializer,
        responses={
            status.HTTP_200_OK: CurrentUserSerializer,
            status.HTTP_400_BAD_REQUEST: SignInErrorSerializer,
            status.HTTP_403_FORBIDDEN: SignInErrorSerializer,
            status.HTTP_429_TOO_MANY_REQUESTS: SignInErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        """Sign the User in, or say why not.

        Args:
            request: Carries the identifier and password.

        Returns:
            The signed-in User's account, or a refusal with its code.
        """
        serializer = SignInSerializer(data=request.data)
        if not serializer.is_valid():
            return _refusal(SignInErrorCode.INVALID_CREDENTIALS, status.HTTP_400_BAD_REQUEST)
        identifier: str = serializer.validated_data["identifier"]
        password: str = serializer.validated_data["password"]
        ip = client_ip(request)

        # NFR-SEC-003: a blocked visitor is refused before the password is checked.
        retry_after = sign_in_retry_after(identifier, ip)
        if retry_after is not None:
            response = _refusal(
                SignInErrorCode.RATE_LIMITED,
                status.HTTP_429_TOO_MANY_REQUESTS,
                retry_after=retry_after,
            )
            response["Retry-After"] = str(retry_after)
            return response

        user = authenticate(request, username=identifier, password=password)
        if user is None:
            record_failed_sign_in(identifier, ip)
            return _refusal(SignInErrorCode.INVALID_CREDENTIALS, status.HTTP_400_BAD_REQUEST)

        # FR-AUTH-004. Only reached with the right password, so it reveals nothing.
        if not user.is_email_verified:
            return _refusal(SignInErrorCode.EMAIL_NOT_VERIFIED, status.HTTP_403_FORBIDDEN)

        clear_failed_sign_ins(identifier)
        # Rotates the session key and the CSRF token.
        login(request._request, user)
        return Response(CurrentUserSerializer(user).data)


class SignOutView(APIView):
    """Ends the signed-in User's session (FR-AUTH-006)."""

    @extend_schema(request=None, responses={status.HTTP_204_NO_CONTENT: None})
    def post(self, request: Request) -> Response:
        """Sign the User out.

        Args:
            request: The signed-in User's request.

        Returns:
            An empty 204 response.
        """
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


def _refusal(code: SignInErrorCode, http_status: int, retry_after: int | None = None) -> Response:
    body: dict[str, str | int] = {"code": code.value, "detail": code.label}
    if retry_after is not None:
        body["retry_after"] = retry_after
    return Response(body, status=http_status)
