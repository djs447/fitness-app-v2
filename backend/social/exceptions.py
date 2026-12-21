"""Errors raised by the social managers when an action breaks a rule."""


class FollowRefusedError(Exception):
    """A Follow or Block that the rules do not allow, such as one across a Block."""
