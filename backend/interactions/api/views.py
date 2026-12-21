from typing import cast

from django.db.models import OuterRef, QuerySet, Subquery
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from interactions.api.pagination import (
    CommentCursorPagination,
    LikerCursorPagination,
    NotificationCursorPagination,
)
from interactions.constants import CARD_COMMENT_COUNT
from interactions.exceptions import CommentDeleteRefusedError, CommentsClosedError
from interactions.managers.comments import CommentManager
from interactions.managers.likes import LikeManager
from interactions.managers.notifications import NotificationManager
from interactions.models import Comment, Like, Notification
from interactions.serializers import (
    CommentSerializer,
    LikeStateSerializer,
    MarkReadSerializer,
    NewCommentSerializer,
    NotificationSerializer,
    UnreadCountSerializer,
)
from social.managers.access import InteractionAccess, WorkoutAccess
from social.managers.users import UserDirectory
from social.serializers import UserSummarySerializer
from workouts.models import Workout


class LikeView(APIView):
    """Likes or unlikes a Workout the viewer may see (FR-INT-001)."""

    @extend_schema(request=None, responses=LikeStateSerializer)
    def put(self, request: Request, pk: int) -> Response:
        """Like the Workout. Liking it again changes nothing.

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The new Like count and the viewer's Like; 404 if the Workout is not open to them.
        """
        viewer = cast(User, request.user)
        LikeManager.like(viewer, _open_workout(viewer, pk))
        return _like_state(viewer, pk)

    @extend_schema(responses=LikeStateSerializer)
    def delete(self, request: Request, pk: int) -> Response:
        """Remove the viewer's Like.

        Args:
            request: The signed-in User's request.
            pk: The Workout's id.

        Returns:
            The new Like count and the viewer's Like.
        """
        viewer = cast(User, request.user)
        LikeManager.unlike(viewer, _open_workout(viewer, pk))
        return _like_state(viewer, pk)


class LikerListView(generics.ListAPIView[User]):
    """Who Liked a Workout, newest Like first, each with a Follow state (FR-INT-002)."""

    serializer_class = UserSummarySerializer
    pagination_class = LikerCursorPagination

    def get_queryset(self) -> QuerySet[User]:
        """Start from the Users whose Likes on this Workout the viewer may see.

        Returns:
            The likers, annotated with liked_at and follow_state.
        """
        viewer = cast(User, self.request.user)
        workout = _open_workout(viewer, self.kwargs["pk"])
        liked_at = Like.objects.filter(workout=workout, user=OuterRef("pk")).values("created_at")
        likers = (
            User.objects.annotate(liked_at=Subquery(liked_at))
            .filter(liked_at__isnull=False)
            .exclude(pk__in=WorkoutAccess.blocked_either_way(viewer))
        )
        return UserDirectory.with_follow_state(likers, viewer)


class CommentListView(generics.ListCreateAPIView[Comment]):
    """A Workout's Comments, oldest first, and a new one (FR-INT-003, FR-INT-004)."""

    serializer_class = CommentSerializer
    pagination_class = CommentCursorPagination

    def get_queryset(self) -> QuerySet[Comment]:
        """Start from the Comments the viewer may see on this Workout.

        Returns:
            The Comments, with their authors and Workout loaded.
        """
        viewer = cast(User, self.request.user)
        workout = _open_workout(viewer, self.kwargs["pk"])
        return _comments_on(viewer, workout)

    def get_serializer_context(self) -> dict[str, object]:
        """Give the serializer the viewer, to say which Comments they may delete.

        Returns:
            The context.
        """
        return {**super().get_serializer_context(), "viewer": self.request.user}

    @extend_schema(request=NewCommentSerializer, responses={201: CommentSerializer, 403: None})
    def post(self, request: Request, pk: int) -> Response:
        """Add a Comment to the Workout.

        Args:
            request: Carries the Comment's text.
            pk: The Workout's id.

        Returns:
            The new Comment; 404 if the Workout is not open to the viewer.

        Raises:
            PermissionDenied: If the owner has turned comments off.
        """
        viewer = cast(User, request.user)
        workout = _open_workout(viewer, pk)
        incoming = NewCommentSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        try:
            comment = CommentManager.add(viewer, workout, incoming.validated_data["body"])
        except CommentsClosedError as error:
            raise PermissionDenied(str(error)) from error
        return Response(self.get_serializer(comment).data, status=status.HTTP_201_CREATED)


class LatestCommentListView(generics.ListAPIView[Comment]):
    """A Workout's latest three Comments, the oldest of them first, for its Workout Card."""

    serializer_class = CommentSerializer
    pagination_class = None

    def get_queryset(self) -> QuerySet[Comment]:
        """Return the latest Comments the viewer may see on this Workout.

        Returns:
            Up to three Comments, oldest first.
        """
        viewer = cast(User, self.request.user)
        workout = _open_workout(viewer, self.kwargs["pk"])
        latest = _comments_on(viewer, workout).order_by("-created_at", "-id")[:CARD_COMMENT_COUNT]
        return (
            Comment.objects.filter(pk__in=[c.pk for c in latest])
            .select_related("author", "workout")
            .order_by("created_at", "id")
        )

    def get_serializer_context(self) -> dict[str, object]:
        """Give the serializer the viewer, to say which Comments they may delete.

        Returns:
            The context.
        """
        return {**super().get_serializer_context(), "viewer": self.request.user}


class CommentDetailView(APIView):
    """Deletes one Comment (FR-INT-005). Comments are never edited."""

    @extend_schema(responses={204: None, 403: None})
    def delete(self, request: Request, pk: int) -> Response:
        """Delete a Comment the viewer may see, if they are its author or the owner.

        Args:
            request: The signed-in User's request.
            pk: The Comment's id.

        Returns:
            An empty 204; 404 if the viewer cannot see it.

        Raises:
            PermissionDenied: If the viewer is neither the author nor the owner.
        """
        viewer = cast(User, request.user)
        comment = get_object_or_404(
            InteractionAccess.comments_seen_by(viewer).select_related("workout"), pk=pk
        )
        try:
            CommentManager.delete(viewer, comment)
        except CommentDeleteRefusedError as error:
            raise PermissionDenied(str(error)) from error
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationListView(generics.ListAPIView[Notification]):
    """The signed-in User's Notifications, newest first, 20 at a time (FR-INT-008)."""

    serializer_class = NotificationSerializer
    pagination_class = NotificationCursorPagination

    def get_queryset(self) -> QuerySet[Notification]:
        """Start from the Notifications the viewer may see.

        Returns:
            Their Notifications, leaving out any from Users across a Block.
        """
        return NotificationManager.for_recipient(cast(User, self.request.user))


class UnreadNotificationCountView(APIView):
    """How many Notifications the signed-in User has not seen, for the bell (FR-INT-008)."""

    @extend_schema(responses=UnreadCountSerializer)
    def get(self, request: Request) -> Response:
        """Count the viewer's unread Notifications.

        Args:
            request: The signed-in User's request.

        Returns:
            The unread count.
        """
        count = NotificationManager.unread_count(cast(User, request.user))
        return Response(UnreadCountSerializer({"unread_count": count}).data)


class MarkNotificationsReadView(APIView):
    """Marks read the Notifications the viewer was shown on opening the list (FR-INT-008)."""

    @extend_schema(request=MarkReadSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        """Mark read every unread Notification up to the newest one shown.

        Args:
            request: Carries up_to, the newest Notification's id.

        Returns:
            An empty 204.
        """
        incoming = MarkReadSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        NotificationManager.mark_read(cast(User, request.user), incoming.validated_data["up_to"])
        return Response(status=status.HTTP_204_NO_CONTENT)


def _open_workout(viewer: User, pk: int) -> Workout:
    return get_object_or_404(InteractionAccess.workouts_open_to(viewer), pk=pk)


def _comments_on(viewer: User, workout: Workout) -> QuerySet[Comment]:
    return (
        InteractionAccess.comments_seen_by(viewer)
        .filter(workout=workout)
        .select_related("author", "workout")
    )


def _like_state(viewer: User, pk: int) -> Response:
    state = {
        # The same Likes the Workout's like_count counts, so the two always agree.
        "like_count": InteractionAccess.likes_seen_by(viewer).filter(workout_id=pk).count(),
        "viewer_has_liked": Like.objects.filter(user=viewer, workout_id=pk).exists(),
    }
    return Response(LikeStateSerializer(state).data)
