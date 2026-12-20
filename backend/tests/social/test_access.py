"""Tests for the Workout access rules: who may see which Workout.

Follow and Block do not exist yet. Their cases (an accepted Follower sees a
Followers Workout; a Block hides Workouts both ways) arrive with the Follow
model, and until then a Followers Workout is seen by its owner alone.
"""

import pytest

from accounts.models import User
from social.constants import Visibility
from social.managers.access import WorkoutAccess
from tests.factories import UserFactory, WorkoutFactory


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
@pytest.mark.parametrize("state", ["processing", "failed"])
def test_others_never_see_unfinished_workouts(user: User, state: str) -> None:
    """Only Ready Workouts are seen by anyone but their owner."""
    # FR-WKT-008
    WorkoutFactory.create(visibility=Visibility.EVERYONE, **{state: True})

    assert not WorkoutAccess.visible_to(user).exists()
