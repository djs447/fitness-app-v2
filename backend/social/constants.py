"""Reusable domain strings and enums for this app, named with CONTEXT.md terms."""

from django.db import models


class Visibility(models.TextChoices):
    """Who can see a Workout (FR-SOC-005 to FR-SOC-007)."""

    EVERYONE = "everyone", "Everyone"
    FOLLOWERS = "followers", "Followers"
    ONLY_ME = "only_me", "Only Me"


class FollowStatus(models.TextChoices):
    """Where a Follow stands: waiting as a Follow Request, or accepted (FR-SOC-003)."""

    REQUESTED = "requested", "Requested"
    ACCEPTED = "accepted", "Accepted"


class FollowState(models.TextChoices):
    """How the viewer stands toward another User, as a Follow button shows it (FR-SOC-010).

    Blocked means the viewer has blocked them, so the button offers Unblock.
    """

    NOT_FOLLOWING = "not_following", "Follow"
    REQUESTED = "requested", "Requested"
    FOLLOWING = "following", "Following"
    BLOCKED = "blocked", "Blocked"


# FR-SOC-009: searching starts at this many characters.
SEARCH_MIN_LENGTH = 2
# Users per page of search results.
USER_PAGE_SIZE = 20
# FR-SOC-003: how many pending Follow Requests the Followers menu lists at once.
FOLLOW_REQUEST_LIST_SIZE = 20
