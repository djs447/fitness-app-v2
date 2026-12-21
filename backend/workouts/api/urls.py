from django.urls import URLPattern, path

from workouts.api.views import (
    ActivityTypeListView,
    FeedListView,
    FitFileDownloadView,
    FitUploadView,
    MyWorkoutListView,
    WorkoutCreateView,
    WorkoutDetailView,
)

app_name = "workouts"

urlpatterns: list[URLPattern] = [
    path("", WorkoutCreateView.as_view(), name="list"),
    path("feed/", FeedListView.as_view(), name="feed"),
    path("mine/", MyWorkoutListView.as_view(), name="mine"),
    path("activity-types/", ActivityTypeListView.as_view(), name="activity-types"),
    path("<int:pk>/", WorkoutDetailView.as_view(), name="detail"),
    path("<int:pk>/fit-file/", FitFileDownloadView.as_view(), name="fit-file"),
    path("uploads/", FitUploadView.as_view(), name="upload"),
]
