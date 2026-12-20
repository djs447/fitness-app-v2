"""Reusable domain strings and enums for this app, named with CONTEXT.md terms."""

from django.db import models


class Visibility(models.TextChoices):
    """Who can see a Workout (FR-SOC-005 to FR-SOC-007)."""

    EVERYONE = "everyone", "Everyone"
    FOLLOWERS = "followers", "Followers"
    ONLY_ME = "only_me", "Only Me"
