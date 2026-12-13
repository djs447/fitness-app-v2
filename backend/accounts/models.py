from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """A person with an account, identified by a Username and an Email."""
