"""Django admin registrations. Register a ModelAdmin for every model here (C-005)."""

from django.contrib import admin
from django.db.models import QuerySet
from django.forms import ModelForm
from django.http import HttpRequest

from social.constants import FollowStatus
from social.managers.blocks import BlockManager
from social.managers.follows import FollowManager
from social.models import Block, Follow


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin[Follow]):
    """Lets site operators see Follows and answer Follow Requests (C-005)."""

    list_display = ("follower", "followed", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("follower__username", "followed__username")
    list_select_related = ("follower", "followed")
    raw_id_fields = ("follower", "followed")
    actions = ("accept_requests",)

    @admin.action(description="Accept the selected Follow Requests")
    def accept_requests(self, request: HttpRequest, queryset: QuerySet[Follow]) -> None:
        """Accept each selected request through the same rule the API uses.

        Args:
            request: The admin request.
            queryset: The Follows the operator selected.
        """
        pending = list(queryset.filter(status=FollowStatus.REQUESTED).select_related("followed"))
        for follow in pending:
            FollowManager.accept(follow.followed, follow.pk)
        self.message_user(request, f"Accepted {len(pending)} Follow Request(s).")


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin[Block]):
    """Lets site operators see and manage Blocks (C-005)."""

    list_display = ("blocker", "blocked", "created_at")
    search_fields = ("blocker__username", "blocked__username")
    list_select_related = ("blocker", "blocked")
    raw_id_fields = ("blocker", "blocked")

    def save_model(
        self, request: HttpRequest, obj: Block, form: ModelForm[Block], change: bool
    ) -> None:
        """Save a new Block through BlockManager, so Follows between the pair go too.

        Args:
            request: The admin request.
            obj: The Block from the form.
            form: The bound admin form.
            change: Whether an existing Block is being edited.
        """
        if change:
            super().save_model(request, obj, form, change)
            return
        saved = BlockManager.block(obj.blocker, obj.blocked)
        # The admin redirects to the saved object, so it needs the stored row's id.
        obj.pk = saved.pk
