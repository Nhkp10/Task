from django.urls import path

from tasks import views

app_name = "tasks"

urlpatterns = [
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/tasks/", views.admin_task_list, name="admin_task_list"),
    path("admin-panel/tasks/create/", views.admin_task_create, name="admin_task_create"),
    path(
        "admin-panel/tasks/<int:task_id>/edit/",
        views.admin_task_edit,
        name="admin_task_edit",
    ),
    path(
        "admin-panel/tasks/<int:task_id>/delete/",
        views.admin_task_delete,
        name="admin_task_delete",
    ),
    path("dashboard/", views.user_dashboard, name="user_dashboard"),
    path("my-tasks/", views.user_task_list, name="user_task_list"),
    path(
        "my-tasks/<int:task_id>/status/",
        views.user_task_update_status,
        name="user_task_update_status",
    ),
]
