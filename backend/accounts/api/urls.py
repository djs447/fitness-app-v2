from django.urls import URLPattern, path

from accounts.api.views import (
    CsrfCookieView,
    CurrentUserView,
    SettingsView,
    SignInView,
    SignOutView,
)

app_name = "accounts"

urlpatterns: list[URLPattern] = [
    path("me/", CurrentUserView.as_view(), name="me"),
    path("settings/", SettingsView.as_view(), name="settings"),
    path("csrf/", CsrfCookieView.as_view(), name="csrf"),
    path("sign-in/", SignInView.as_view(), name="sign-in"),
    path("sign-out/", SignOutView.as_view(), name="sign-out"),
]
