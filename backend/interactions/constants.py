"""Reusable domain strings and enums for this app, named with CONTEXT.md terms."""

from django.db import models

# FR-INT-003: a Comment is plain text of 1 to 500 characters.
COMMENT_MAX_LENGTH = 500
# Comments per page on the Workout page.
COMMENT_PAGE_SIZE = 20
# FR-FEED-005: how many of the latest Comments a Workout Card opens.
CARD_COMMENT_COUNT = 3
# Likers per page in the likers list.
LIKER_PAGE_SIZE = 20
# Notifications per page in the bell's list.
NOTIFICATION_PAGE_SIZE = 20


class NotificationKind(models.TextChoices):
    """What a Notification tells its recipient about (FR-INT-007)."""

    FOLLOW = "follow", "Follow"
    FOLLOW_REQUEST = "follow_request", "Follow Request"
    LIKE = "like", "Like"
    COMMENT = "comment", "Comment"
