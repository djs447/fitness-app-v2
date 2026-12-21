"""Tests for the Workout access rules: who may see which Workout."""

import pytest

from accounts.models import User
from social.constants import Visibility
from social.managers.access import WorkoutAccess
from social.managers.follows import FollowManager
from tests.factories import BlockFactory, FollowFactory, UserFactory, WorkoutFactory


@pytest.mark.django_db
@pytest.mark.parametrize("visibility", list(Visibility))
def test_owner_sees_their_ready_workout_at_any_visibility(user: User, visibility: str) -> None:
    """An owner always sees their own Ready Workouts."""
    workout = WorkoutFactory.create(owner=user, visibility=visibility)

    assert workout in WorkoutAccess.visible_to(user)


@pytest.mark.django_db
@pytest.mark.parametrize("state", ["processing", "failed"])
def test_owner_sees_their_unfinished_workouts(user: User, state: str) -> None:
    """Processing and Failed Workouts stay visible to their owner, as placeholders."""
    # FR-WKT-008
    workout = WorkoutFactory.create(owner=user, **{state: True})

    assert workout in WorkoutAccess.visible_to(user)


@pytest.mark.django_db
def test_non_follower_sees_only_everyone_workouts(user: User) -> None:
    """A User who does not follow the owner sees only Everyone Workouts."""
    # FR-SOC-007
    owner = UserFactory.create()
    public = WorkoutFactory.create(owner=owner, visibility=Visibility.EVERYONE)
    WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS)
    WorkoutFactory.create(owner=owner, visibility=Visibility.ONLY_ME)

    assert list(WorkoutAccess.visible_to(user)) == [public]


@pytest.mark.django_db
def test_accepted_follower_sees_everyone_and_followers_workouts(user: User) -> None:
    """An accepted Follower sees Everyone and Followers Workouts, never Only Me ones."""
    # FR-SOC-007
    owner = UserFactory.create()
    FollowFactory.create(follower=user, followed=owner)
    public = WorkoutFactory.create(owner=owner, visibility=Visibility.EVERYONE)
    followers = WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS)
    WorkoutFactory.create(owner=owner, visibility=Visibility.ONLY_ME)

    assert set(WorkoutAccess.visible_to(user)) == {public, followers}


@pytest.mark.django_db
def test_pending_follow_request_grants_no_followers_access(user: User) -> None:
    """A Follow Request not yet accepted sees no more than a non-Follower."""
    # FR-SOC-003
    owner = UserFactory.create()
    FollowFactory.create(follower=user, followed=owner, requested=True)
    WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS)

    assert not WorkoutAccess.visible_to(user).exists()


@pytest.mark.django_db
def test_following_is_one_way(user: User) -> None:
    """Being followed by someone gives no access to their Followers Workouts."""
    # FR-SOC-001
    owner = UserFactory.create()
    FollowFactory.create(follower=owner, followed=user)
    WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS)

    assert not WorkoutAccess.visible_to(user).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("state", ["processing", "failed"])
def test_others_never_see_unfinished_workouts(user: User, state: str) -> None:
    """Only Ready Workouts are seen by anyone but their owner, Followers included."""
    # FR-WKT-008
    owner = UserFactory.create()
    FollowFactory.create(follower=user, followed=owner)
    WorkoutFactory.create(owner=owner, visibility=Visibility.EVERYONE, **{state: True})
    WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS, **{state: True})

    assert not WorkoutAccess.visible_to(user).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_block_in_either_direction_hides_workouts(user: User, viewer_is_blocker: bool) -> None:
    """A Block hides every Workout of the other User, Everyone ones included."""
    # FR-SOC-012
    other = UserFactory.create()
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=other)
    else:
        BlockFactory.create(blocker=other, blocked=user)
    WorkoutFactory.create(owner=other, visibility=Visibility.EVERYONE)

    assert not WorkoutAccess.visible_to(user).exists()


@pytest.mark.django_db
def test_block_does_not_hide_the_blockers_own_workouts(user: User) -> None:
    """Blocking someone never hides the viewer's own Workouts from themself."""
    BlockFactory.create(blocker=user)
    own = WorkoutFactory.create(owner=user)

    assert list(WorkoutAccess.visible_to(user)) == [own]


@pytest.mark.django_db
def test_unfollowed_viewer_loses_access_at_once(user: User) -> None:
    """Access is worked out on every query, so unfollowing takes effect immediately."""
    # FR-SOC-008
    owner = UserFactory.create()
    FollowFactory.create(follower=user, followed=owner)
    workout = WorkoutFactory.create(owner=owner, visibility=Visibility.FOLLOWERS)
    assert workout in WorkoutAccess.visible_to(user)

    FollowManager.remove_follower(owner, user)

    assert workout not in WorkoutAccess.visible_to(user)
