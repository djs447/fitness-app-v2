from rest_framework import serializers

from accounts.models import User


class CurrentUserSerializer(serializers.ModelSerializer[User]):
    """The signed-in User's own account, as the SPA needs it to start."""

    class Meta:
        model = User
        fields = ("id", "username")
        read_only_fields = fields
