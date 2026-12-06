from django.urls import path

from accounts import views

app_name = "accounts"

urlpatterns = [
    path("", views.home_redirect, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("change-password/", views.change_password_view, name="change_password"),
    path("admin-panel/users/", views.admin_user_list, name="admin_user_list"),
    path("admin-panel/users/create/", views.admin_user_create, name="admin_user_create"),
    path(
        "admin-panel/users/<int:user_id>/",
        views.admin_user_detail,
        name="admin_user_detail",
    ),
    path(
        "admin-panel/users/<int:user_id>/edit/",
        views.admin_user_edit,
        name="admin_user_edit",
    ),
    path(
        "admin-panel/users/<int:user_id>/reset-password/",
        views.admin_user_reset_password,
        name="admin_user_reset_password",
    ),
    path(
        "admin-panel/users/<int:user_id>/toggle-active/",
        views.admin_user_toggle_active,
        name="admin_user_toggle_active",
    ),
    path(
        "admin-panel/users/<int:user_id>/delete/",
        views.admin_user_delete,
        name="admin_user_delete",
    ),
]
