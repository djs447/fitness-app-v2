from rest_framework.pagination import CursorPagination

from social.constants import USER_PAGE_SIZE


class UsernameCursorPagination(CursorPagination):
    """Pages Users alphabetically by Username, ignoring case.

    Needs the username_key annotation UserDirectory.search() adds. Usernames
    are unique ignoring case, so the key alone orders every page exactly.
    """

    page_size = USER_PAGE_SIZE
    ordering = "username_key"
