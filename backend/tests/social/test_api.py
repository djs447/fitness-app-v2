"""Tests for the social API: User search, Follow, Follow Requests and Block."""

from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import FollowState, FollowStatus
from social.models import Block, Follow
from tests.factories import BlockFactory, FollowFactory, UserFactory


def usernames(page: dict[str, Any]) -> list[str]:
    """Return the Usernames on one page of results, in order.

    Args:
        page: A decoded page of User results.

    Returns:
        The Usernames, in the order the page lists them.
    """
    return [item["username"] for item in page["results"]]


def search(client: APIClient, text: str) -> Any:  # noqa: ANN401 -- DRF test response
    """Search for Users as the client's User.

    Args:
        client: The signed-in client.
        text: The search text.

    Returns:
        The response.
    """
    return client.get(reverse("social:user-search"), {"q": text})


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("social:user-search", []),
        ("social:user-detail", [1]),
        ("social:follow", [1]),
        ("social:block", [1]),
        ("social:block-list", []),
        ("social:follow-request-list", []),
        ("social:follow-request-accept", [1]),
    ],
)
def test_visitor_is_refused(api_client: APIClient, name: str, args: list[int]) -> None:
    """Every social endpoint needs a signed-in User."""
    # FR-AUTH-009, NFR-SEC-005
    response = api_client.get(reverse(name, args=args))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_search_matches_username_or_display_name(signed_in_client: APIClient) -> None:
    """Search finds Users by part of their Username or display name, ignoring case."""
    # FR-SOC-009
    UserFactory.create(username="trailrunner")
    UserFactory.create(username="swimmer", display_name="Trail Blazer")
    UserFactory.create(username="cyclist")

    response = search(signed_in_client, "TRAIL")

    assert response.status_code == status.HTTP_200_OK
    assert usernames(response.json()) == ["swimmer", "trailrunner"]


def test_search_needs_two_characters(signed_in_client: APIClient) -> None:
    """A search shorter than two characters is refused."""
    response = search(signed_in_client, "a")

    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_search_leaves_out_the_searcher(signed_in_client: APIClient, user: User) -> None:
    """The searcher never finds themself."""
    response = search(signed_in_client, user.username)

    assert usernames(response.json()) == []


def test_search_leaves_out_users_who_blocked_me(signed_in_client: APIClient, user: User) -> None:
    """A User who blocked the searcher is not found."""
    # FR-SOC-009, FR-SOC-012
    blocker = UserFactory.create(username="hidden")
    BlockFactory.create(blocker=blocker, blocked=user)

    response = search(signed_in_client, "hidden")

    assert usernames(response.json()) == []


def test_search_shows_each_users_follow_state(signed_in_client: APIClient, user: User) -> None:
    """Each result says how the searcher stands toward them, for the Follow button."""
    # FR-SOC-010
    FollowFactory.create(follower=user, followed=UserFactory.create(username="match_a"))
    FollowFactory.create(
        follower=user, followed=UserFactory.create(username="match_b"), requested=True
    )
    BlockFactory.create(blocker=user, blocked=UserFactory.create(username="match_c"))
    UserFactory.create(username="match_d")
    # Being followed by someone is not the same as following them.
    FollowFactory.create(follower=UserFactory.create(username="match_e"), followed=user)

    response = search(signed_in_client, "match_")

    states = {item["username"]: item["follow_state"] for item in response.json()["results"]}
    assert states == {
        "match_a": FollowState.FOLLOWING,
        "match_b": FollowState.REQUESTED,
        "match_c": FollowState.BLOCKED,
        "match_d": FollowState.NOT_FOLLOWING,
        "match_e": FollowState.NOT_FOLLOWING,
    }


def test_search_pages_twenty_at_a_time(signed_in_client: APIClient) -> None:
    """Results come 20 at a time, and the next page carries on."""
    for n in range(25):
        UserFactory.create(username=f"runner{n:02d}")

    first = search(signed_in_client, "runner").json()
    second = signed_in_client.get(first["next"]).json()

    assert usernames(first) == [f"runner{n:02d}" for n in range(20)]
    assert usernames(second) == [f"runner{n:02d}" for n in range(20, 25)]


def test_user_detail_gives_follow_state(signed_in_client: APIClient, user: User) -> None:
    """One User's summary carries the viewer's Follow state toward them."""
    follow = FollowFactory.create(follower=user)

    response = signed_in_client.get(reverse("social:user-detail", args=[follow.followed.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": follow.followed.pk,
        "username": follow.followed.username,
        "display_name": follow.followed.display_name,
        "follow_state": FollowState.FOLLOWING,
    }


def test_user_who_blocked_me_is_not_found(signed_in_client: APIClient, user: User) -> None:
    """A blocker's summary answers 404, as if they did not exist."""
    # FR-SOC-012
    block = BlockFactory.create(blocked=user)

    response = signed_in_client.get(reverse("social:user-detail", args=[block.blocker.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_follow_takes_effect_at_once(signed_in_client: APIClient, user: User) -> None:
    """Following a User without Approve Followers makes the viewer a Follower."""
    # FR-SOC-002
    other = UserFactory.create()

    response = signed_in_client.post(reverse("social:follow", args=[other.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["follow_state"] == FollowState.FOLLOWING
    assert Follow.objects.get(follower=user, followed=other).status == FollowStatus.ACCEPTED


def test_follow_waits_as_a_request(signed_in_client: APIClient) -> None:
    """Following a User who approves Followers sends a Follow Request."""
    # FR-SOC-003
    other = UserFactory.create(approve_followers=True)

    response = signed_in_client.post(reverse("social:follow", args=[other.pk]))

    assert response.json()["follow_state"] == FollowState.REQUESTED


@pytest.mark.parametrize("requested", [True, False])
def test_unfollow_or_cancel_request(
    signed_in_client: APIClient, user: User, requested: bool
) -> None:
    """Deleting the Follow ends it, or withdraws a request still waiting."""
    # FR-SOC-004
    follow = FollowFactory.create(follower=user, requested=requested)

    response = signed_in_client.delete(reverse("social:follow", args=[follow.followed.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["follow_state"] == FollowState.NOT_FOLLOWING
    assert not Follow.objects.exists()


def test_cannot_follow_a_user_who_blocked_me(signed_in_client: APIClient, user: User) -> None:
    """A blocked User cannot Follow the blocker, and learns nothing about them."""
    # FR-SOC-012
    block = BlockFactory.create(blocked=user)

    response = signed_in_client.post(reverse("social:follow", args=[block.blocker.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert not Follow.objects.exists()


def test_cannot_follow_a_user_i_blocked(signed_in_client: APIClient, user: User) -> None:
    """Following someone the viewer has blocked is refused until they unblock."""
    block = BlockFactory.create(blocker=user)

    response = signed_in_client.post(reverse("social:follow", args=[block.blocked.pk]))

    assert response.status_code == status.HTTP_409_CONFLICT
    assert not Follow.objects.exists()


def test_cannot_follow_myself(signed_in_client: APIClient, user: User) -> None:
    """A User cannot Follow themself."""
    response = signed_in_client.post(reverse("social:follow", args=[user.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_block_removes_follows_and_says_blocked(signed_in_client: APIClient, user: User) -> None:
    """Blocking a User removes Follows both ways and answers with the Blocked state."""
    # FR-SOC-011
    other = UserFactory.create()
    FollowFactory.create(follower=user, followed=other)
    FollowFactory.create(follower=other, followed=user)

    response = signed_in_client.post(reverse("social:block", args=[other.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["follow_state"] == FollowState.BLOCKED
    assert not Follow.objects.exists()
    assert Block.objects.filter(blocker=user, blocked=other).exists()


def test_can_block_a_user_who_blocked_me(signed_in_client: APIClient, user: User) -> None:
    """A Block does not stop the blocked User from blocking back."""
    block = BlockFactory.create(blocked=user)

    response = signed_in_client.post(reverse("social:block", args=[block.blocker.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert Block.objects.filter(blocker=user, blocked=block.blocker).exists()


def test_cannot_block_myself(signed_in_client: APIClient, user: User) -> None:
    """A User cannot Block themself."""
    response = signed_in_client.post(reverse("social:block", args=[user.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_unblock_restores_no_follow(signed_in_client: APIClient, user: User) -> None:
    """Unblocking removes the Block and leaves the pair not following."""
    # FR-SOC-013
    block = BlockFactory.create(blocker=user)

    response = signed_in_client.delete(reverse("social:block", args=[block.blocked.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["follow_state"] == FollowState.NOT_FOLLOWING
    assert not Block.objects.exists()


def test_block_list_shows_only_users_i_blocked(signed_in_client: APIClient, user: User) -> None:
    """The Blocked list holds the Users the viewer blocked, by Username."""
    # FR-SOC-013
    BlockFactory.create(blocker=user, blocked=UserFactory.create(username="zed"))
    BlockFactory.create(blocker=user, blocked=UserFactory.create(username="amy"))
    BlockFactory.create(blocked=user)

    response = signed_in_client.get(reverse("social:block-list"))

    assert [item["username"] for item in response.json()] == ["amy", "zed"]


def test_follow_requests_list_waiting_requests(signed_in_client: APIClient, user: User) -> None:
    """The Followers menu gets the requests waiting for the viewer, newest first."""
    # FR-SOC-003
    older = FollowFactory.create(followed=user, requested=True)
    newer = FollowFactory.create(followed=user, requested=True)
    FollowFactory.create(followed=user)
    FollowFactory.create(requested=True)

    body = signed_in_client.get(reverse("social:follow-request-list")).json()

    assert body["count"] == 2
    assert [item["id"] for item in body["results"]] == [newer.pk, older.pk]
    assert body["results"][0]["follower"]["username"] == newer.follower.username


def test_follow_requests_list_at_most_twenty(signed_in_client: APIClient, user: User) -> None:
    """The list holds the latest 20 requests, and the count gives the full number."""
    FollowFactory.create_batch(22, followed=user, requested=True)

    body = signed_in_client.get(reverse("social:follow-request-list")).json()

    assert body["count"] == 22
    assert len(body["results"]) == 20


def test_accept_follow_request(signed_in_client: APIClient, user: User) -> None:
    """Accepting a request makes the requester a Follower."""
    # FR-SOC-003
    request = FollowFactory.create(followed=user, requested=True)

    response = signed_in_client.post(reverse("social:follow-request-accept", args=[request.pk]))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    request.refresh_from_db()
    assert request.status == FollowStatus.ACCEPTED


def test_decline_follow_request(signed_in_client: APIClient, user: User) -> None:
    """Declining a request removes it."""
    # FR-SOC-003
    request = FollowFactory.create(followed=user, requested=True)

    response = signed_in_client.post(reverse("social:follow-request-decline", args=[request.pk]))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Follow.objects.exists()


@pytest.mark.parametrize("action", ["accept", "decline"])
def test_cannot_answer_someone_elses_request(signed_in_client: APIClient, action: str) -> None:
    """A request made to another User answers 404 and stays waiting."""
    request = FollowFactory.create(requested=True)

    response = signed_in_client.post(reverse(f"social:follow-request-{action}", args=[request.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND
    request.refresh_from_db()
    assert request.status == FollowStatus.REQUESTED
