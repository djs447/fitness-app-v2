from rest_framework import serializers

from accounts.models import User
from social.constants import SEARCH_MIN_LENGTH, FollowState
from social.models import Follow


class UserNameSerializer(serializers.ModelSerializer[User]):
    """Who a User is, as a list of names shows them."""

    class Meta:
        model = User
        fields = ("id", "username", "display_name")
        read_only_fields = fields


class UserSummarySerializer(serializers.ModelSerializer[User]):
    """Another User, with the viewer's Follow state toward them (FR-SOC-010).

    Reads follow_state from the annotation UserDirectory adds.
    """

    follow_state = serializers.ChoiceField(choices=FollowState.choices, read_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "display_name", "follow_state")
        read_only_fields = fields


class UserSearchSerializer(serializers.Serializer[None]):
    """The text a User searches others by (FR-SOC-009)."""

    q = serializers.CharField(min_length=SEARCH_MIN_LENGTH, max_length=150)


class FollowRequestSerializer(serializers.ModelSerializer[Follow]):
    """A Follow Request waiting for the viewer's answer (FR-SOC-003)."""

    follower = UserNameSerializer(read_only=True)

    class Meta:
        model = Follow
        fields = ("id", "follower", "created_at")
        read_only_fields = fields


class FollowRequestListSerializer(serializers.Serializer[dict[str, object]]):
    """The latest waiting Follow Requests, and how many wait in all."""

    count = serializers.IntegerField()
    results = FollowRequestSerializer(many=True)
