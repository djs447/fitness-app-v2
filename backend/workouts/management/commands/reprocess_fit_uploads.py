"""Queue every Ready FIT Upload to be read again, e.g. after new Metrics are added."""

from django.core.management.base import BaseCommand

from workouts.managers.fit_upload import FitUploadManager


class Command(BaseCommand):
    """Queues each Ready FIT Upload for re-processing in Celery (FR-WKT-007)."""

    help = "Queue every Ready FIT Upload to be read again from its original file."

    def handle(self, *args: object, **options: object) -> None:
        """Queue the Workouts and say how many.

        Args:
            *args: Positional arguments (none).
            **options: Command options (none).
        """
        ids = FitUploadManager.reprocessable_ids()
        FitUploadManager.queue_reprocessing(ids)
        self.stdout.write(f"Queued {len(ids)} FIT Upload(s) for re-processing.")
