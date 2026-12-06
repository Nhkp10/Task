from django.urls import include, path

from config.views import health_check

urlpatterns = [
    path("health/", health_check, name="health_check"),
    path("", include("accounts.urls")),
    path("", include("projects.urls")),
    path("", include("tasks.urls")),
]

handler403 = "config.views.permission_denied_view"
handler404 = "config.views.page_not_found_view"
