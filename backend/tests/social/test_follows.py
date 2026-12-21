"""Tests for following, Follow Requests, Approve Followers and Blocks."""

import pytest
from django.db import IntegrityError

from accounts.models import User
from social.constants import FollowStatus
from social.exceptions import FollowRefusedError
from social.managers.blocks import BlockManager
from social.managers.follows import FollowManager
from social.models import Block, Follow
from tests.factories import BlockFactory, FollowFactory, UserFactory


def follows_between(first: User, second: User) -> list[Follow]:
    """Return every Follow between two Users, in either direction."""
    return list(
        Follow.objects.filter(follower=first, followed=second)
        | Follow.objects.filter(follower=second, followed=first)
    )


@pytest.mark.django_db
def test_follow_takes_effect_at_once_by_default(user: User) -> None:
    """Without Approve Followers, a new Follow is accepted immediately."""
    # FR-SOC-002
    other = UserFactory.create()

    follow = FollowManager.follow(user, other)

    assert follow.status == FollowStatus.ACCEPTED


@pytest.mark.django_db
def test_follow_becomes_a_request_when_approve_followers_is_on(user: User) -> None:
    """With Approve Followers on, a new Follow waits as a Follow Request."""
    # FR-SOC-003
    other = UserFactory.create(approve_followers=True)

    follow = FollowManager.follow(user, other)

    assert follow.status == FollowStatus.REQUESTED


@pytest.mark.django_db
def test_following_again_keeps_the_existing_follow(user: User) -> None:
    """Following twice changes nothing, and a pending request stays pending."""
    other = UserFactory.create(approve_followers=True)
    first = FollowManager.follow(user, other)

    again = FollowManager.follow(user, other)

    assert again.pk == first.pk
    assert again.status == FollowStatus.REQUESTED


@pytest.mark.django_db
def test_a_user_cannot_follow_themself(user: User) -> None:
    """Following oneself is refused."""
    with pytest.raises(FollowRefusedError):
        FollowManager.follow(user, user)


@pytest.mark.django_db
def test_database_refuses_a_self_follow(user: User) -> None:
    """The database itself refuses a Follow from a User to themself."""
    with pytest.raises(IntegrityError):
        FollowFactory.create(follower=user, followed=user)


@pytest.mark.django_db
@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_follow_is_refused_across_a_block(user: User, viewer_is_blocker: bool) -> None:
    """Neither side of a Block can Follow the other."""
    # FR-SOC-012
    other = UserFactory.create()
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=other)
    else:
        BlockFactory.create(blocker=other, blocked=user)

    with pytest.raises(FollowRefusedError):
        FollowManager.follow(user, other)
    assert not follows_between(user, other)


@pytest.mark.django_db
@pytest.mark.parametrize("requested", [True, False])
def test_unfollow_removes_a_follow_or_a_pending_request(user: User, requested: bool) -> None:
    """Unfollowing ends a Follow, and cancels a request still waiting."""
    # FR-SOC-004
    follow = FollowFactory.create(follower=user, requested=requested)

    FollowManager.unfollow(user, follow.followed)

    assert not Follow.objects.exists()


@pytest.mark.django_db
def test_remove_follower_ends_their_follow(user: User) -> None:
    """A User can remove anyone who follows them."""
    # FR-SOC-004
    follow = FollowFactory.create(followed=user)

    FollowManager.remove_follower(user, follow.follower)

    assert not Follow.objects.exists()


@pytest.mark.django_db
def test_accept_turns_a_request_into_a_follow(user: User) -> None:
    """Accepting a Follow Request makes the requester a Follower."""
    # FR-SOC-003
    request = FollowFactory.create(followed=user, requested=True)

    FollowManager.accept(user, request.pk)

    request.refresh_from_db()
    assert request.status == FollowStatus.ACCEPTED


@pytest.mark.django_db
def test_decline_removes_the_request(user: User) -> None:
    """Declining a Follow Request removes it."""
    # FR-SOC-003
    request = FollowFactory.create(followed=user, requested=True)

    FollowManager.decline(user, request.pk)

    assert not Follow.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("action", ["accept", "decline"])
def test_only_the_followed_user_answers_a_request(user: User, action: str) -> None:
    """A User cannot answer a Follow Request made to someone else."""
    request = FollowFactory.create(requested=True)

    with pytest.raises(Follow.DoesNotExist):
        getattr(FollowManager, action)(user, request.pk)
    request.refresh_from_db()
    assert request.status == FollowStatus.REQUESTED


@pytest.mark.django_db
def test_pending_requests_are_newest_first(user: User) -> None:
    """Only requests still waiting are listed, newest first."""
    # FR-SOC-003
    older = FollowFactory.create(followed=user, requested=True)
    newer = FollowFactory.create(followed=user, requested=True)
    FollowFactory.create(followed=user)
    FollowFactory.create(requested=True)

    assert list(FollowManager.pending_requests_for(user)) == [newer, older]


@pytest.mark.django_db
def test_turning_approve_followers_off_accepts_pending_requests(user: User) -> None:
    """Switching Approve Followers off lets every waiting requester follow."""
    user.approve_followers = True
    user.save()
    FollowFactory.create_batch(2, followed=user, requested=True)

    FollowManager.set_approve_followers(user, enabled=False)

    user.refresh_from_db()
    assert not user.approve_followers
    assert set(Follow.objects.values_list("status", flat=True)) == {FollowStatus.ACCEPTED}


@pytest.mark.django_db
def test_turning_approve_followers_on_keeps_existing_followers(user: User) -> None:
    """Switching Approve Followers on does not turn Followers back into requests."""
    FollowFactory.create(followed=user)

    FollowManager.set_approve_followers(user, enabled=True)

    user.refresh_from_db()
    assert user.approve_followers
    assert Follow.objects.get().status == FollowStatus.ACCEPTED


@pytest.mark.django_db
@pytest.mark.parametrize("requested", [True, False])
def test_block_removes_follows_both_ways(user: User, requested: bool) -> None:
    """Blocking removes any Follow or Follow Request between the two Users."""
    # FR-SOC-011
    other = UserFactory.create()
    FollowFactory.create(follower=user, followed=other, requested=requested)
    FollowFactory.create(follower=other, followed=user, requested=requested)

    BlockManager.block(user, other)

    assert not follows_between(user, other)
    assert Block.objects.filter(blocker=user, blocked=other).exists()


@pytest.mark.django_db
def test_blocking_twice_keeps_one_block(user: User) -> None:
    """Blocking someone already blocked changes nothing."""
    other = UserFactory.create()

    BlockManager.block(user, other)
    BlockManager.block(user, other)

    assert Block.objects.count() == 1


@pytest.mark.django_db
def test_a_user_cannot_block_themself(user: User) -> None:
    """Blocking oneself is refused."""
    with pytest.raises(FollowRefusedError):
        BlockManager.block(user, user)


@pytest.mark.django_db
def test_unblock_does_not_restore_follows(user: User) -> None:
    """Unblocking removes the Block but brings back no earlier Follow."""
    # FR-SOC-013
    other = UserFactory.create()
    FollowFactory.create(follower=other, followed=user)
    BlockManager.block(user, other)

    BlockManager.unblock(user, other)

    assert not Block.objects.exists()
    assert not follows_between(user, other)
