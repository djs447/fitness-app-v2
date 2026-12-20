from django.urls import URLPattern, path

from workouts.api.views import (
    ActivityTypeListView,
    MyWorkoutListView,
    WorkoutCreateView,
    WorkoutDetailView,
)

app_name = "workouts"

urlpatterns: list[URLPattern] = [
    path("", WorkoutCreateView.as_view(), name="list"),
    path("mine/", MyWorkoutListView.as_view(), name="mine"),
    path("activity-types/", ActivityTypeListView.as_view(), name="activity-types"),
    path("<int:pk>/", WorkoutDetailView.as_view(), name="detail"),
]
