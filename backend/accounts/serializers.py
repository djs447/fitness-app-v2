from rest_framework import serializers

from accounts.constants import SignInErrorCode
from accounts.models import User
from social.managers.follows import FollowManager


class CurrentUserSerializer(serializers.ModelSerializer[User]):
    """The signed-in User's own account and the preferences the SPA starts from."""

    class Meta:
        model = User
        fields = ("id", "username", "display_name", "units", "default_visibility")
        read_only_fields = fields


class SettingsSerializer(serializers.ModelSerializer[User]):
    """The preferences a User changes from Settings."""

    class Meta:
        model = User
        fields = ("approve_followers",)

    def update(self, instance: User, validated_data: dict[str, bool]) -> User:
        """Apply changed preferences through their rules.

        Approve Followers goes through FollowManager, which accepts waiting
        Follow Requests when the setting is turned off (FR-SOC-003).

        Args:
            instance: The signed-in User.
            validated_data: The preferences sent.

        Returns:
            The updated User.
        """
        if "approve_followers" in validated_data:
            FollowManager.set_approve_followers(
                instance, enabled=validated_data["approve_followers"]
            )
        return instance


class SignInSerializer(serializers.Serializer[None]):
    """The credentials a visitor signs in with (FR-AUTH-003)."""

    identifier = serializers.CharField(max_length=254, help_text="A Username or an Email.")
    password = serializers.CharField(max_length=4096, trim_whitespace=False, write_only=True)


class SignInErrorSerializer(serializers.Serializer[None]):
    """Why a sign-in was refused, and how long to wait when rate-limited."""

    code = serializers.ChoiceField(choices=SignInErrorCode.choices)
    detail = serializers.CharField()
    retry_after = serializers.IntegerField(
        required=False, help_text="Seconds to wait before trying again. Only when rate-limited."
    )
