"""Django admin registrations. Register a ModelAdmin for every model here (C-005)."""

from django.contrib import admin

from workouts.models import Workout


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin[Workout]):
    """Lets site operators find and manage Workouts through the Django admin (C-005)."""

    list_display = (
        "title",
        "owner",
        "activity_type",
        "start_time",
        "visibility",
        "processing_status",
    )
    list_filter = ("activity_type", "visibility", "processing_status", "source")
    search_fields = ("title", "owner__username")
    list_select_related = ("owner",)
    raw_id_fields = ("owner",)
