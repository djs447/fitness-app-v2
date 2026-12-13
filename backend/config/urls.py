"""Root URL configuration: the Django admin, plus every app's API under /api/."""

from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path

from config.views import HealthView

urlpatterns: list[URLPattern | URLResolver] = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/accounts/", include("accounts.api.urls")),
    path("api/social/", include("social.api.urls")),
    path("api/workouts/", include("workouts.api.urls")),
    path("api/interactions/", include("interactions.api.urls")),
    path("api/profiles/", include("profiles.api.urls")),
]
