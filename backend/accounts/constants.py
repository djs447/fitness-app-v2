"""Reusable domain strings and enums for this app, named with CONTEXT.md terms."""

from django.db import models


class SignInErrorCode(models.TextChoices):
    """Why a sign-in was refused. The SPA shows a message for each code."""

    INVALID_CREDENTIALS = "invalid_credentials", "Username, Email or password is incorrect."
    EMAIL_NOT_VERIFIED = "email_not_verified", "Verify your Email before signing in."
    RATE_LIMITED = "rate_limited", "Too many failed sign-in attempts. Try again later."


class UnitSystem(models.TextChoices):
    """The units a User sees measurements in (FR-PROF-033). Storage is always SI."""

    METRIC = "metric", "Metric"
    IMPERIAL = "imperial", "Imperial"
