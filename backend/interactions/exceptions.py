"""Errors raised by the interactions managers when an action breaks a rule."""


class CommentsClosedError(Exception):
    """The Workout's owner has turned comments off (FR-INT-006)."""


class CommentDeleteRefusedError(Exception):
    """Only a Comment's author and the Workout's owner may delete it (FR-INT-005)."""
