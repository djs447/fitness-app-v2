from django.urls import URLPattern, path

from accounts.api.views import CsrfCookieView, CurrentUserView

app_name = "accounts"

urlpatterns: list[URLPattern] = [
    path("me/", CurrentUserView.as_view(), name="me"),
    path("csrf/", CsrfCookieView.as_view(), name="csrf"),
]
