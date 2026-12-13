from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Reports that the API process is up, for uptime monitoring."""

    # Open to visitors: it returns no User data and monitors cannot sign in.
    permission_classes = (AllowAny,)

    @extend_schema(
        responses=inline_serializer("Health", fields={"status": serializers.CharField()})
    )
    def get(self, request: Request) -> Response:
        """Return a fixed status.

        Args:
            request: The incoming request.

        Returns:
            `{"status": "ok"}`.
        """
        return Response({"status": "ok"})
