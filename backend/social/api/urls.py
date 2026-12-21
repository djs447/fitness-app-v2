from django.urls import URLPattern, path

from social.api.views import (
    BlockListView,
    BlockView,
    FollowRequestAcceptView,
    FollowRequestDeclineView,
    FollowRequestListView,
    FollowView,
    UserDetailView,
    UserSearchView,
)

app_name = "social"

urlpatterns: list[URLPattern] = [
    path("users/", UserSearchView.as_view(), name="user-search"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
    path("users/<int:pk>/follow/", FollowView.as_view(), name="follow"),
    path("users/<int:pk>/block/", BlockView.as_view(), name="block"),
    path("blocks/", BlockListView.as_view(), name="block-list"),
    path("follow-requests/", FollowRequestListView.as_view(), name="follow-request-list"),
    path(
        "follow-requests/<int:pk>/accept/",
        FollowRequestAcceptView.as_view(),
        name="follow-request-accept",
    ),
    path(
        "follow-requests/<int:pk>/decline/",
        FollowRequestDeclineView.as_view(),
        name="follow-request-decline",
    ),
]
