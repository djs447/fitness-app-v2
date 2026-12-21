from typing import cast

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import ListSerializer
from rest_framework.views import APIView

from accounts.models import User
from social.managers.access import InteractionAccess, RouteAccess, WorkoutAccess
from workouts.activity_types import ACTIVITY_TYPES, ActivityType
from workouts.api.pagination import StartTimeKeysetPagination
from workouts.api.permissions import IsOwnerOrReadOnly
from workouts.constants import WorkoutSource
from workouts.managers.feed import FeedManager
from workouts.managers.workouts import WorkoutQuerySet
from workouts.models import Workout
from workouts.serializers import (
    ActivityTypeSerializer,
    FitUploadEditSerializer,
    FitUploadSerializer,
    ManualEntrySerializer,
    MetricSeriesSerializer,
    RouteSerializer,
    WorkoutSerializer,
)


class ActivityTypeListView(APIView):
    """Serves every Activity Type definition, so the SPA keeps no copy (FR-MET-002)."""

    @extend_schema(responses=ActivityTypeSerializer(many=True))
    def get(self, request: Request) -> Response:
        """List the Activity Types in menu order.

        Args:
            request: The signed-in User's request.

        Returns:
            Every definition.
        """
        serializer = ListSerializer[list[ActivityType]](
            list(ACTIVITY_TYPES.values()), child=ActivityTypeSerializer()
        )
        return Response(serializer.data)


@extend_schema_view(
    post=extend_schema(request=ManualEntrySerializer, responses={201: WorkoutSerializer})
)
class WorkoutCreateView(generics.CreateAPIView[Workout]):
    """Creates a Manual Entry Workout for the signed-in User (FR-WKT-010)."""

    serializer_class = ManualEntrySerializer


@extend_schema_view(patch=extend_schema(request=ManualEntrySerializer, responses=WorkoutSerializer))
class WorkoutDetailView(generics.RetrieveUpdateDestroyAPIView[Workout]):
    """Reads one Workout the viewer may see; its owner can also edit or delete it."""

    serializer_class = WorkoutSerializer
    permission_classes = (IsAuthenticated, IsOwnerOrReadOnly)
    # Every edit sends the whole form; PUT adds nothing over PATCH.
    http_method_names = ("get", "patch", "delete", "head", "options")

    def get_serializer_class(
        self,
    ) -> type[WorkoutSerializer | ManualEntrySerializer | FitUploadEditSerializer]:
        """Read with WorkoutSerializer; edit by the rules of how the Workout was made.

        A Manual Entry takes every field; a FIT Upload only those that are not
        recorded data (FR-WKT-023, FR-WKT-024).

        Returns:
            The serializer for this request's method and Workout.
        """
        if self.request.method in SAFE_METHODS:
            return WorkoutSerializer
        # Schema generation has no Workout to look at; it documents Manual Entry.
        if getattr(self, "swagger_fake_view", False):
            return ManualEntrySerializer
        if self.get_object().source == WorkoutSource.FIT_UPLOAD:
            return FitUploadEditSerializer
        return ManualEntrySerializer

    def get_queryset(self) -> WorkoutQuerySet:
        """Start from the Workouts the viewer may see, so others answer 404.

        Returns:
            The viewer's visible Workouts, with their Like and Comment counts.
        """
        viewer = cast(User, self.request.user)
        return _for_display(WorkoutAccess.visible_to(viewer).with_owner(), viewer)


class MyWorkoutListView(generics.ListAPIView[Workout]):
    """My Workouts: the signed-in User's own Workouts, 20 at a time (FR-FEED-008)."""

    serializer_class = WorkoutSerializer
    pagination_class = StartTimeKeysetPagination

    def get_queryset(self) -> WorkoutQuerySet:
        """Start from the viewer's own Workouts.

        Returns:
            Every Workout the signed-in User owns, with their Like and Comment counts.
        """
        viewer = cast(User, self.request.user)
        return _for_display(Workout.objects.filter(owner=viewer).with_owner(), viewer)

    def list(self, request: Request) -> Response:
        """Return one page, with unfinished uploads above the first.

        Processing and Failed Workouts have no start time to page by, and there
        are only ever a few, so they all come with the first page (FR-WKT-008).

        Args:
            request: The request, with an optional page cursor.

        Returns:
            The page and the link to the next one.
        """
        own = self.get_queryset()
        paginator = cast(StartTimeKeysetPagination, self.paginator)
        page = paginator.paginate_queryset(own.ready(), request)
        if paginator.is_first_page:
            page = [*own.unfinished().order_by("-created_at", "-id"), *page]
        return paginator.get_paginated_response(self.get_serializer(page, many=True).data)


class FeedListView(generics.ListAPIView[Workout]):
    """The Feed: the viewer's own Workouts and those of Users they follow, 20 at a time.

    Ordered by start time, newest first, and paged by keyset so new Workouts
    never shift a page (FR-FEED-002, FR-FEED-003, FR-FEED-004).
    """

    serializer_class = WorkoutSerializer
    pagination_class = StartTimeKeysetPagination

    def get_queryset(self) -> WorkoutQuerySet:
        """Start from the Workouts in the signed-in User's Feed.

        Returns:
            The Feed's Ready Workouts with their Like and Comment counts; the
            paginator orders them.
        """
        viewer = cast(User, self.request.user)
        return _for_display(FeedManager.workouts_for(viewer), viewer)


@extend_schema_view(
    post=extend_schema(
        request={"multipart/form-data": FitUploadSerializer}, responses={201: WorkoutSerializer}
    )
)
class FitUploadView(generics.CreateAPIView[Workout]):
    """Accepts one .FIT file and creates its Processing Workout (FR-WKT-001, FR-WKT-006)."""

    serializer_class = FitUploadSerializer
    parser_classes = (MultiPartParser,)


class FitFileDownloadView(APIView):
    """Serves a FIT Upload's original file to its owner, and to no one else (NFR-SEC-006)."""

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    def get(self, request: Request, pk: int) -> FileResponse:
        """Stream the original file as a download.

        The lookup starts from the viewer's own Workouts, so anyone else's
        answers 404 whatever its Visibility (ADR-0003).

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The file, as an attachment.
        """
        workout = get_object_or_404(
            Workout.objects.filter(owner=cast(User, request.user)).exclude(fit_file=""), pk=pk
        )
        return FileResponse(
            workout.fit_file.open("rb"),
            as_attachment=True,
            filename=f"workout-{workout.pk}.fit",
            content_type="application/octet-stream",
        )


class RouteView(APIView):
    """A Workout's Route, for the map, to those allowed to see it (FR-MET-005, FR-WKT-025)."""

    @extend_schema(responses=RouteSerializer)
    def get(self, request: Request, pk: int) -> Response:
        """Return the Route's points.

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The points; 404 if there is no Route the viewer may see.
        """
        route = get_object_or_404(
            RouteAccess.routes_seen_by(cast(User, request.user)), workout_id=pk
        )
        return Response(RouteSerializer(route).data)


class RouteThumbnailView(APIView):
    """A Route's thumbnail image for Workout Cards (FR-FEED-005).

    Served through the same access rules as the Route, never from a public URL.
    """

    @extend_schema(responses={(200, "image/svg+xml"): bytes})
    def get(self, request: Request, pk: int) -> HttpResponse:
        """Return the thumbnail as an SVG image.

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The image; 404 if there is no Route the viewer may see.
        """
        route = get_object_or_404(
            RouteAccess.routes_seen_by(cast(User, request.user)), workout_id=pk
        )
        response = HttpResponse(route.thumbnail_svg, content_type="image/svg+xml")
        # Drawn by this system, but an SVG can carry script: forbid anything active.
        response["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'"
        # Only this browser may keep it, as access can change (FR-SOC-008).
        response["Cache-Control"] = "private, max-age=300"
        return response


class MetricSeriesView(APIView):
    """A Workout's Metrics over time, for its charts (FR-MET-004, FR-SOC-007)."""

    @extend_schema(responses=MetricSeriesSerializer)
    def get(self, request: Request, pk: int) -> Response:
        """Return the series.

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The series; 404 if there are none the viewer may see.
        """
        series = get_object_or_404(
            RouteAccess.series_seen_by(cast(User, request.user)), workout_id=pk
        )
        return Response(MetricSeriesSerializer(series).data)


def _for_display(workouts: WorkoutQuerySet, viewer: User) -> WorkoutQuerySet:
    # Every Workout response carries its counts and whether the viewer sees a Route.
    return RouteAccess.with_route_flag(InteractionAccess.with_counts(workouts, viewer), viewer)
