from rest_framework.pagination import CursorPagination

from interactions.constants import (
    COMMENT_PAGE_SIZE,
    LIKER_PAGE_SIZE,
    NOTIFICATION_PAGE_SIZE,
)


class CommentCursorPagination(CursorPagination):
    """Pages a Workout's Comments oldest first (FR-INT-004).

    A cursor, not an offset, so a Comment added meanwhile never repeats one.
    """

    page_size = COMMENT_PAGE_SIZE
    ordering = ("created_at", "id")


class LikerCursorPagination(CursorPagination):
    """Pages a Workout's likers, newest Like first.

    Needs the liked_at annotation the likers view adds.
    """

    page_size = LIKER_PAGE_SIZE
    ordering = ("-liked_at", "-id")


class NotificationCursorPagination(CursorPagination):
    """Pages a User's Notifications, newest first."""

    page_size = NOTIFICATION_PAGE_SIZE
    ordering = ("-created_at", "-id")
