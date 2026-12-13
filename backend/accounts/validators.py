from django.contrib.auth.validators import UnicodeUsernameValidator
from django.utils.deconstruct import deconstructible


@deconstructible
class UsernameValidator(UnicodeUsernameValidator):
    """Django's Username rules without "@", so an "@" always means an Email at sign-in."""

    regex = r"^[\w.+-]+\Z"
    message = "Enter a valid Username. Use only letters, numbers and the characters . + - _"
