from typing import cast

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from social.api.pagination import UsernameCursorPagination
from social.constants import FOLLOW_REQUEST_LIST_SIZE
from social.exceptions import FollowRefusedError
from social.managers.blocks import BlockManager
from social.managers.follows import FollowManager
from social.managers.users import UserDirectory
from social.models import Follow
from social.serializers import (
    FollowRequestListSerializer,
    UserSearchSerializer,
    UserSummarySerializer,
)


@extend_schema(parameters=[OpenApiParameter("q", str, required=True)])
class UserSearchView(generics.ListAPIView[User]):
    """Finds other Users by Username or display name, 20 at a time (FR-SOC-009)."""

    serializer_class = UserSummarySerializer
    pagination_class = UsernameCursorPagination

    def get_queryset(self) -> QuerySet[User]:
        """Check the search text, then find the matching Users.

        Returns:
            The Users the viewer may find who match.
        """
        query = UserSearchSerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        return UserDirectory.search(cast(User, self.request.user), query.validated_data["q"])


class UserDetailView(generics.RetrieveAPIView[User]):
    """One other User's summary and Follow state, for a Follow button (FR-SOC-010)."""

    serializer_class = UserSummarySerializer

    def get_queryset(self) -> QuerySet[User]:
        """Start from the Users the viewer may find, so a blocker answers 404.

        Returns:
            The findable Users.
        """
        return UserDirectory.findable_by(cast(User, self.request.user))


class FollowView(APIView):
    """Follows another User, or unfollows them and withdraws a request (FR-SOC-001 to 004)."""

    @extend_schema(request=None, responses={200: UserSummarySerializer, 409: None})
    def post(self, request: Request, pk: int) -> Response:
        """Follow a User, or send a Follow Request when they approve Followers.

        Args:
            request: The signed-in User's request.
            pk: The User to follow.

        Returns:
            Their summary with the new Follow state; 404 if they cannot be found,
            409 if the viewer has blocked them.
        """
        viewer = cast(User, request.user)
        target = get_object_or_404(UserDirectory.findable_by(viewer), pk=pk)
        try:
            FollowManager.follow(viewer, target)
        except FollowRefusedError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return _summary(UserDirectory.findable_by(viewer), pk)

    @extend_schema(responses=UserSummarySerializer)
    def delete(self, request: Request, pk: int) -> Response:
        """Stop following a User, or withdraw a Follow Request.

        Args:
            request: The signed-in User's request.
            pk: The User to unfollow.

        Returns:
            Their summary with the new Follow state.
        """
        viewer = cast(User, request.user)
        target = get_object_or_404(UserDirectory.findable_by(viewer), pk=pk)
        FollowManager.unfollow(viewer, target)
        return _summary(UserDirectory.findable_by(viewer), pk)


class BlockView(APIView):
    """Blocks or unblocks another User (FR-SOC-011, FR-SOC-013)."""

    @extend_schema(request=None, responses=UserSummarySerializer)
    def post(self, request: Request, pk: int) -> Response:
        """Block a User, removing every Follow between the two.

        Args:
            request: The signed-in User's request.
            pk: The User to block.

        Returns:
            Their summary, now Blocked.
        """
        viewer = cast(User, request.user)
        target = get_object_or_404(UserDirectory.blockable_by(viewer), pk=pk)
        BlockManager.block(viewer, target)
        return _summary(UserDirectory.blockable_by(viewer), pk)

    @extend_schema(responses=UserSummarySerializer)
    def delete(self, request: Request, pk: int) -> Response:
        """Unblock a User. No earlier Follow comes back.

        Args:
            request: The signed-in User's request.
            pk: The User to unblock.

        Returns:
            Their summary with the new Follow state.
        """
        viewer = cast(User, request.user)
        target = get_object_or_404(UserDirectory.blockable_by(viewer), pk=pk)
        BlockManager.unblock(viewer, target)
        return _summary(UserDirectory.blockable_by(viewer), pk)


class BlockListView(generics.ListAPIView[User]):
    """The Users the viewer has blocked, by Username (FR-SOC-013).

    Unpaged: a User blocks few others, and Settings lists them all.
    """

    serializer_class = UserSummarySerializer
    pagination_class = None

    def get_queryset(self) -> QuerySet[User]:
        """Start from the Users the viewer has blocked.

        Returns:
            The blocked Users.
        """
        return UserDirectory.blocked_by(cast(User, self.request.user))


class FollowRequestListView(APIView):
    """The Follow Requests waiting for the viewer's answer (FR-SOC-003)."""

    @extend_schema(responses=FollowRequestListSerializer)
    def get(self, request: Request) -> Response:
        """List the latest waiting requests, and how many wait in all.

        Args:
            request: The signed-in User's request.

        Returns:
            The count and the latest requests, newest first.
        """
        pending = FollowManager.pending_requests_for(cast(User, request.user))
        body = {"count": pending.count(), "results": pending[:FOLLOW_REQUEST_LIST_SIZE]}
        return Response(FollowRequestListSerializer(body).data)


class FollowRequestAcceptView(APIView):
    """Accepts a Follow Request, making the requester a Follower (FR-SOC-003)."""

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, pk: int) -> Response:
        """Accept one of the viewer's waiting requests.

        Args:
            request: The signed-in User's request.
            pk: The Follow Request's id.

        Returns:
            An empty 204; 404 if no such request waits for the viewer.

        Raises:
            NotFound: If no such request waits for the viewer.
        """
        try:
            FollowManager.accept(cast(User, request.user), pk)
        except Follow.DoesNotExist as error:
            raise NotFound from error
        return Response(status=status.HTTP_204_NO_CONTENT)


class FollowRequestDeclineView(APIView):
    """Declines a Follow Request, removing it (FR-SOC-003)."""

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, pk: int) -> Response:
        """Decline one of the viewer's waiting requests.

        Args:
            request: The signed-in User's request.
            pk: The Follow Request's id.

        Returns:
            An empty 204.

        Raises:
            NotFound: If no such request waits for the viewer.
        """
        try:
            FollowManager.decline(cast(User, request.user), pk)
        except Follow.DoesNotExist as error:
            raise NotFound from error
        return Response(status=status.HTTP_204_NO_CONTENT)


def _summary(users: QuerySet[User], pk: int) -> Response:
    return Response(UserSummarySerializer(users.get(pk=pk)).data)
