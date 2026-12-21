from typing import Any

from rest_framework import serializers

from accounts.models import User
from interactions.constants import COMMENT_MAX_LENGTH
from interactions.managers.comments import CommentManager
from interactions.models import Comment
from social.serializers import UserNameSerializer


class LikeStateSerializer(serializers.Serializer[dict[str, Any]]):
    """A Workout's Like count and whether the viewer Likes it, after a change."""

    like_count = serializers.IntegerField()
    viewer_has_liked = serializers.BooleanField()


class CommentSerializer(serializers.ModelSerializer[Comment]):
    """A Comment as the viewer reads it, and whether they may delete it (FR-INT-004).

    Needs the viewer in the context as "viewer".
    """

    author = UserNameSerializer(read_only=True)
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "body", "created_at", "can_delete")
        read_only_fields = ("id", "author", "created_at", "can_delete")

    def get_can_delete(self, comment: Comment) -> bool:
        """Say whether the viewer may delete this Comment (FR-INT-005).

        Args:
            comment: The Comment.

        Returns:
            True for its author and the Workout's owner.
        """
        viewer: User = self.context["viewer"]
        return CommentManager.can_delete(viewer, comment)


class NewCommentSerializer(serializers.Serializer[None]):
    """The text of a new Comment: 1 to 500 characters once trimmed (FR-INT-003)."""

    body = serializers.CharField(
        max_length=COMMENT_MAX_LENGTH,
        trim_whitespace=True,
        error_messages={
            "blank": "Write something to Comment.",
            "max_length": f"A Comment is at most {COMMENT_MAX_LENGTH} characters.",
        },
    )
