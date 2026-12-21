"""Signal handlers that keep stored files in step with Workouts."""

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from workouts.models import Workout


@receiver(post_delete, sender=Workout)
def delete_fit_file(sender: type[Workout], instance: Workout, **kwargs: object) -> None:
    """Delete a Workout's original file once its deletion is committed (FR-WKT-026).

    Runs for every way a Workout is deleted, one by one or in bulk, so no file
    outlives its Workout. Waiting for the commit keeps the file if the
    deletion is rolled back.

    Args:
        sender: The Workout model.
        instance: The deleted Workout.
        **kwargs: The signal's other arguments.
    """
    name = instance.fit_file.name
    if not name:
        return
    storage = instance.fit_file.storage
    transaction.on_commit(lambda: storage.delete(name))
