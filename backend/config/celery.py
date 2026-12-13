"""Celery application for background work: FIT parsing, Route thumbnails, emails and cleanup.

Settings prefixed `CELERY_` in config/settings.py configure it. Tasks live in each
app's `tasks.py` and are found automatically.
"""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
