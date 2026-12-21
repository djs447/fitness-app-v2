from django.apps import AppConfig


class WorkoutsConfig(AppConfig):
    """Owns Workout, Activity Type, FIT parsing, Route, Metrics and the Feed."""

    name = "workouts"

    def ready(self) -> None:
        """Connect the signal handlers that delete a Workout's file with it."""
        # Imported for its receivers; the import connects them.
        from workouts import signals  # noqa: F401 -- needs the app registry, so not at module level
