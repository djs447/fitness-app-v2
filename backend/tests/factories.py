"""Model factories for tests: one factory per model, with faker-backed defaults."""

import factory
from django.utils import timezone

from accounts.models import User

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
