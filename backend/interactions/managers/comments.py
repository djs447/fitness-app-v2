from accounts.models import User
from interactions.exceptions import CommentDeleteRefusedError, CommentsClosedError
from interactions.managers.notifications import NotificationManager
from interactions.models import Comment
from workouts.models import Workout


class CommentManager:
    """The rules for adding and deleting Comments (FR-INT-003, FR-INT-005, FR-INT-006).

    Callers pass Workouts and Comments already found among those the User may
    see, so the access rules are applied before anything here runs.
    """

    @classmethod
    def add(cls, author: User, workout: Workout, body: str) -> Comment:
        """Add a Comment to a Workout.

        Args:
            author: The User commenting.
            workout: A Workout open to them.
            body: The text, already trimmed and checked for length.

        Returns:
            The new Comment.

        Raises:
            CommentsClosedError: If the owner has turned comments off.
        """
        if not workout.allow_comments:
            raise CommentsClosedError("Comments are turned off for this Workout.")
        comment = Comment.objects.create(author=author, workout=workout, body=body)
        NotificationManager.comment_made(comment)
        return comment

    @classmethod
    def can_delete(cls, viewer: User, comment: Comment) -> bool:
        """Say whether the viewer may delete a Comment: its author or the Workout's owner.

        Args:
            viewer: The signed-in User.
            comment: The Comment, with its Workout loaded.

        Returns:
            True if they may delete it.
        """
        return viewer.pk in (comment.author_id, comment.workout.owner_id)

    @classmethod
    def delete(cls, viewer: User, comment: Comment) -> None:
        """Delete a Comment. Comments are never edited, only deleted.

        Args:
            viewer: The signed-in User.
            comment: A Comment they may see, with its Workout loaded.

        Raises:
            CommentDeleteRefusedError: If the viewer is neither the author nor
                the Workout's owner.
        """
        if not cls.can_delete(viewer, comment):
            raise CommentDeleteRefusedError(
                "Only the author or the Workout's owner can delete this Comment."
            )
        comment.delete()
