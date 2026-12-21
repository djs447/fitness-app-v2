"""Celery tasks for FIT Uploads. Each takes primary keys and is idempotent."""

from celery import shared_task

from workouts.managers.fit_upload import FitUploadManager


@shared_task
def read_fit_upload(workout_id: int) -> None:
    """Read a Processing Workout's file and make it Ready or Failed (FR-WKT-001).

    Args:
        workout_id: The Workout's id.
    """
    FitUploadManager.process(workout_id)


@shared_task
def delete_old_failed_workouts() -> None:
    """Delete Failed Workouts older than 30 days, with their files (FR-WKT-009)."""
    FitUploadManager.delete_old_failed()


@shared_task
def reprocess_fit_upload(workout_id: int) -> None:
    """Read a Ready FIT Upload's file again and swap in its data (FR-WKT-007).

    Args:
        workout_id: The Workout's id.
    """
    FitUploadManager.reprocess(workout_id)
