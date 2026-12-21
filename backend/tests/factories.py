"""Model factories for tests: one factory per model, with faker-backed defaults."""

from datetime import timedelta

import factory
from django.utils import timezone

from accounts.models import User
from interactions.constants import NotificationKind
from interactions.models import Comment, Like, Notification
from social.constants import FollowStatus, Visibility
from social.models import Block, Follow
from workouts.constants import ProcessingStatus, WorkoutSource
from workouts.models import Workout

DEFAULT_PASSWORD = "correct-horse-battery-staple"


class UserFactory(factory.django.DjangoModelFactory[User]):
    """Builds a verified User with a unique Username and Email and a known password."""

    class Meta:
        model = User

    class Params:
        username_base = factory.Faker("user_name")
        email_domain = factory.Faker("free_email_domain")
        # A User who has not yet followed their Email verification link.
        unverified = factory.Trait(email_verified_at=None)

    # The sequence suffix keeps random names unique across one test run.
    username = factory.LazyAttributeSequence(lambda o, n: f"{o.username_base}{n}")
    email = factory.LazyAttributeSequence(lambda o, n: f"{o.username_base}{n}@{o.email_domain}")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    password = factory.django.Password(DEFAULT_PASSWORD)
    # Verified by default, so the User can sign in.
    email_verified_at = factory.LazyFunction(timezone.now)


class WorkoutFactory(factory.django.DjangoModelFactory[Workout]):
    """Builds a Ready Manual Entry Run that anyone signed in can see."""

    class Meta:
        model = Workout

    class Params:
        # A FIT Upload whose file is still being read: no start time or duration yet.
        processing = factory.Trait(
            source=WorkoutSource.FIT_UPLOAD,
            processing_status=ProcessingStatus.PROCESSING,
            start_time=None,
            duration=None,
            distance=None,
            elevation_gain=None,
            activity_type="",
            title="",
        )
        # A FIT Upload whose file could not become a Workout.
        failed = factory.Trait(
            source=WorkoutSource.FIT_UPLOAD,
            processing_status=ProcessingStatus.FAILED,
            start_time=None,
            duration=None,
            distance=None,
            elevation_gain=None,
            activity_type="",
            title="",
        )

    owner = factory.SubFactory(UserFactory)
    # Run takes every Metric the factory fills in, so any random values are valid for it.
    activity_type = "run"
    title = factory.Faker("sentence", nb_words=3)
    description = factory.Faker("paragraph")
    # Distinct, strictly older start times, so newest-first order is predictable.
    start_time = factory.Sequence(lambda n: timezone.now() - timedelta(days=1, minutes=n))
    time_zone = factory.Faker("random_element", elements=["UTC", "America/Denver", "Europe/Paris"])
    duration = factory.Faker("pyint", min_value=60, max_value=4 * 3600)
    distance = factory.Faker("pyfloat", min_value=100, max_value=42195, right_digits=1)
    elevation_gain = factory.Faker("pyfloat", min_value=0, max_value=1500, right_digits=1)
    average_heart_rate = factory.Faker("pyint", min_value=90, max_value=190)
    location = factory.Faker("city")
    visibility = Visibility.EVERYONE
    source = WorkoutSource.MANUAL_ENTRY
    processing_status = ProcessingStatus.READY


class FollowFactory(factory.django.DjangoModelFactory[Follow]):
    """Builds an accepted Follow from one new User to another."""

    class Meta:
        model = Follow

    class Params:
        # A Follow Request still waiting for the followed User's answer.
        requested = factory.Trait(status=FollowStatus.REQUESTED)

    follower = factory.SubFactory(UserFactory)
    followed = factory.SubFactory(UserFactory)
    status = FollowStatus.ACCEPTED


class BlockFactory(factory.django.DjangoModelFactory[Block]):
    """Builds a Block by one new User of another."""

    class Meta:
        model = Block

    blocker = factory.SubFactory(UserFactory)
    blocked = factory.SubFactory(UserFactory)


class LikeFactory(factory.django.DjangoModelFactory[Like]):
    """Builds a Like by a new User on a new Ready Workout."""

    class Meta:
        model = Like

    user = factory.SubFactory(UserFactory)
    workout = factory.SubFactory(WorkoutFactory)


class CommentFactory(factory.django.DjangoModelFactory[Comment]):
    """Builds a Comment by a new User on a new Ready Workout."""

    class Meta:
        model = Comment

    author = factory.SubFactory(UserFactory)
    workout = factory.SubFactory(WorkoutFactory)
    body = factory.Faker("text", max_nb_chars=200)


class NotificationFactory(factory.django.DjangoModelFactory[Notification]):
    """Builds an unread Like Notification from one new User to another."""

    class Meta:
        model = Notification

    class Params:
        # Already seen by its recipient.
        read = factory.Trait(read_at=factory.LazyFunction(timezone.now))

    recipient = factory.SubFactory(UserFactory)
    actor = factory.SubFactory(UserFactory)
    kind = NotificationKind.LIKE
    workout = factory.SubFactory(WorkoutFactory, owner=factory.SelfAttribute("..recipient"))
    read_at = None
