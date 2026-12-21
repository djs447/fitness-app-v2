"""Django admin registrations. Register a ModelAdmin for every model here (C-005)."""

from django.contrib import admin

from interactions.models import Comment, Like, Notification


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin[Like]):
    """Lets site operators see Likes (C-005)."""

    list_display = ("user", "workout", "created_at")
    search_fields = ("user__username", "workout__title")
    list_select_related = ("user", "workout")
    raw_id_fields = ("user", "workout")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin[Comment]):
    """Lets site operators find and remove Comments (C-005)."""

    list_display = ("author", "workout", "created_at")
    search_fields = ("author__username", "workout__title", "body")
    list_select_related = ("author", "workout")
    raw_id_fields = ("author", "workout")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin[Notification]):
    """Lets site operators see Notifications (C-005)."""

    list_display = ("recipient", "actor", "kind", "created_at", "read_at")
    list_filter = ("kind",)
    search_fields = ("recipient__username", "actor__username")
    list_select_related = ("recipient", "actor")
    raw_id_fields = ("recipient", "actor", "workout", "like", "comment", "follow")
