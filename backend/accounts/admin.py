from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone

from accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin[User]):
    """Lets site operators manage Users through the Django admin (C-005)."""

    list_display = ("username", "email", "email_verified_at", "is_staff")
    list_filter = (*DjangoUserAdmin.list_filter, "email_verified_at")
    fieldsets = (
        *(DjangoUserAdmin.fieldsets or ()),
        ("Email verification", {"fields": ("email_verified_at",)}),
        (
            "Profile and preferences",
            {"fields": ("display_name", "units", "default_visibility", "approve_followers")},
        ),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "email", "password1", "password2")}),
    )
    # Changed only through Settings, whose rule also accepts pending Follow Requests.
    readonly_fields = ("approve_followers",)
    actions = ("mark_email_verified",)

    @admin.action(description="Mark the selected Users' Emails as verified")
    def mark_email_verified(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        """Verify the selected Users' Emails so they can sign in.

        Args:
            request: The admin request.
            queryset: The Users the operator selected.
        """
        updated = queryset.filter(email_verified_at__isnull=True).update(
            email_verified_at=timezone.now()
        )
        self.message_user(request, f"Marked {updated} Email(s) as verified.")
