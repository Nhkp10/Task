from django.urls import path

from projects import views

app_name = "projects"

urlpatterns = [
    path("admin-panel/projects/", views.admin_project_list, name="admin_project_list"),
    path(
        "admin-panel/projects/create/",
        views.admin_project_create,
        name="admin_project_create",
    ),
    path(
        "admin-panel/projects/<int:project_id>/",
        views.admin_project_detail,
        name="admin_project_detail",
    ),
    path(
        "admin-panel/projects/<int:project_id>/edit/",
        views.admin_project_edit,
        name="admin_project_edit",
    ),
    path(
        "admin-panel/projects/<int:project_id>/delete/",
        views.admin_project_delete,
        name="admin_project_delete",
    ),
    path(
        "admin-panel/projects/<int:project_id>/members/<int:user_id>/remove/",
        views.admin_project_remove_member,
        name="admin_project_remove_member",
    ),
    path(
        "admin-panel/api/projects/<int:project_id>/members/",
        views.admin_project_members_json,
        name="admin_project_members_json",
    ),
    path("my-projects/", views.user_project_list, name="user_project_list"),
    path(
        "my-projects/<int:project_id>/",
        views.user_project_detail,
        name="user_project_detail",
    ),
]
