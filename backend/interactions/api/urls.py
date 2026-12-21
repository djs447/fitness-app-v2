from django.urls import URLPattern, path

from interactions.api.views import (
    CommentDetailView,
    CommentListView,
    LatestCommentListView,
    LikerListView,
    LikeView,
)

app_name = "interactions"

urlpatterns: list[URLPattern] = [
    path("workouts/<int:pk>/like/", LikeView.as_view(), name="like"),
    path("workouts/<int:pk>/likes/", LikerListView.as_view(), name="likers"),
    path("workouts/<int:pk>/comments/", CommentListView.as_view(), name="comments"),
    path(
        "workouts/<int:pk>/comments/latest/",
        LatestCommentListView.as_view(),
        name="latest-comments",
    ),
    path("comments/<int:pk>/", CommentDetailView.as_view(), name="comment"),
]
