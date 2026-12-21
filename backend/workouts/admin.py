"""Django admin registrations. Register a ModelAdmin for every model here (C-005)."""

from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest

from workouts.managers.fit_upload import FitUploadManager
from workouts.models import MetricSeries, Route, Workout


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
    raw_id_fields = ("owner", "duplicate_of")
    actions = ("reprocess",)

    @admin.action(description="Re-process the selected FIT Uploads")
    def reprocess(self, request: HttpRequest, queryset: QuerySet[Workout]) -> None:
        """Queue the selected Ready FIT Uploads to be read again (FR-WKT-007).

        Args:
            request: The admin request.
            queryset: The Workouts the operator selected.
        """
        eligible = set(FitUploadManager.reprocessable_ids())
        chosen = [pk for pk in queryset.values_list("pk", flat=True) if pk in eligible]
        FitUploadManager.queue_reprocessing(chosen)
        self.message_user(request, f"Queued {len(chosen)} FIT Upload(s) for re-processing.")


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin[Route]):
    """Lets site operators find Routes (C-005)."""

    list_display = ("workout",)
    raw_id_fields = ("workout",)


@admin.register(MetricSeries)
class MetricSeriesAdmin(admin.ModelAdmin[MetricSeries]):
    """Lets site operators find Metric series (C-005)."""

    list_display = ("workout",)
    raw_id_fields = ("workout",)
