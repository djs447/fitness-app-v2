import base64
import binascii
from datetime import datetime
from typing import Any

from django.db.models import Q
from rest_framework.exceptions import NotFound
from rest_framework.pagination import BasePagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.utils.urls import replace_query_param

from workouts.constants import WORKOUT_PAGE_SIZE
from workouts.managers.workouts import WorkoutQuerySet
from workouts.models import Workout


class StartTimeKeysetPagination(BasePagination):
    """Pages Ready Workouts newest first by keyset on (start time, id) (FR-FEED-004).

    The cursor is the last Workout's start time and id, so the next page starts
    strictly after it. A Workout added in between never shifts a page, so
    nothing is skipped or repeated, and each page is one indexed range query
    (NFR-PERF-001). The queryset must hold only Workouts with a start time.
    """

    cursor_query_param = "cursor"
    page_size = WORKOUT_PAGE_SIZE

    def paginate_queryset(  # type: ignore[override]  # narrows DRF's QuerySet to Workouts
        self, queryset: WorkoutQuerySet, request: Request, view: object = None
    ) -> list[Workout]:
        """Return one page, and remember whether another follows.

        Args:
            queryset: Ready Workouts, in any order; this sorts them.
            request: The request, whose cursor parameter says where to start.
            view: The calling view (unused).

        Returns:
            Up to page_size Workouts.

        Raises:
            NotFound: If the cursor cannot be read.
        """
        self.request = request
        self.is_first_page = self.cursor_query_param not in request.query_params
        position = self._decode(request.query_params.get(self.cursor_query_param))
        if position is not None:
            start_time, pk = position
            queryset = queryset.filter(
                Q(start_time__lt=start_time) | Q(start_time=start_time, id__lt=pk)
            )
        # One row past the page says whether another page follows, with no COUNT.
        rows = list(queryset.newest_first()[: self.page_size + 1])
        self.next_position = None
        if len(rows) > self.page_size:
            rows = rows[: self.page_size]
            last = rows[-1]
            if last.start_time is None:
                raise ValueError("Keyset paging needs Workouts with a start time.")
            self.next_position = (last.start_time, last.pk)
        return rows

    def get_paginated_response(self, data: Any) -> Response:  # noqa: ANN401 -- serialized page
        """Wrap a serialized page with the link to the next one.

        Args:
            data: The serialized Workouts.

        Returns:
            The response body: next and results.
        """
        return Response({"next": self._next_link(), "results": data})

    def get_paginated_response_schema(self, schema: dict[str, Any]) -> dict[str, Any]:
        """Describe the paged response for the OpenAPI schema.

        Args:
            schema: The schema of the results list.

        Returns:
            The schema of the whole response.
        """
        return {
            "type": "object",
            "required": ["next", "results"],
            "properties": {
                "next": {"type": "string", "format": "uri", "nullable": True},
                "results": schema,
            },
        }

    def get_schema_operation_parameters(self, view: object) -> list[dict[str, Any]]:
        """Describe the cursor query parameter for the OpenAPI schema.

        Args:
            view: The paged view.

        Returns:
            The cursor parameter.
        """
        return [
            {
                "name": self.cursor_query_param,
                "required": False,
                "in": "query",
                "description": "Where the page starts: the next link of the page before.",
                "schema": {"type": "string"},
            }
        ]

    def _next_link(self) -> str | None:
        if self.next_position is None:
            return None
        start_time, pk = self.next_position
        token = base64.urlsafe_b64encode(f"{start_time.isoformat()}|{pk}".encode()).decode()
        return replace_query_param(
            self.request.build_absolute_uri(), self.cursor_query_param, token
        )

    def _decode(self, token: str | None) -> tuple[datetime, int] | None:
        if token is None:
            return None
        try:
            start_text, pk_text = base64.urlsafe_b64decode(token).decode().split("|")
            start_time = datetime.fromisoformat(start_text)
            pk = int(pk_text)
        except (binascii.Error, UnicodeDecodeError, ValueError) as error:
            raise NotFound("That page cursor is not valid.") from error
        # A cursor always comes from an aware start time; anything else was tampered with.
        if start_time.tzinfo is None:
            raise NotFound("That page cursor is not valid.")
        return start_time, pk
