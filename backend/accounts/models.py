from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """A person with an account, identified by a Username and an Email.

    A custom User model from the first migration, so account fields such as
    preferences can be added later without swapping the model.
    """
