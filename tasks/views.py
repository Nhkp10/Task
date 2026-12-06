import logging

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, regular_user_required
from projects.models import Project, ProjectMembership
from tasks.forms import AdminTaskForm, UserTaskStatusForm
from tasks.models import Task

User = get_user_model()
logger = logging.getLogger("task_app")


@admin_required
def admin_dashboard(request):
    """Display system-wide project, user, task, and overdue metrics for Admins."""
    today = timezone.localdate()
    all_tasks = Task.objects.select_related("project", "assigned_to")

    overdue_tasks = all_tasks.filter(deadline__lt=today).exclude(
        status=Task.Status.COMPLETED
    )
    recent_tasks = all_tasks.order_by("-updated_at")[:8]
    recent_projects = Project.objects.order_by("-created_at")[:5]

    context = {
        "total_projects": Project.objects.count(),
        "total_users": User.objects.filter(is_active=True).count(),
        "total_tasks": all_tasks.count(),
        "not_started_count": all_tasks.filter(status=Task.Status.NOT_STARTED).count(),
        "in_progress_count": all_tasks.filter(status=Task.Status.IN_PROGRESS).count(),
        "completed_count": all_tasks.filter(status=Task.Status.COMPLETED).count(),
        "overdue_count": overdue_tasks.count(),
        "overdue_tasks": overdue_tasks[:6],
        "recent_tasks": recent_tasks,
        "recent_projects": recent_projects,
    }
    return render(request, "admin/dashboard.html", context)


@admin_required
def admin_task_list(request):
    """List and filter all tasks across projects."""
    today = timezone.localdate()
    query = request.GET.get("q", "").strip()
    project_filter = request.GET.get("project", "").strip()
    status_filter = request.GET.get("status", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    overdue_filter = request.GET.get("overdue", "").strip()

    tasks = Task.objects.select_related("project", "assigned_to").order_by(
        "deadline", "-created_at"
    )

    if query:
        tasks = tasks.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(assigned_to__username__icontains=query)
        )
    if project_filter:
        tasks = tasks.filter(project_id=project_filter)
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if overdue_filter == "1":
        tasks = tasks.filter(deadline__lt=today).exclude(status=Task.Status.COMPLETED)

    return render(
        request,
        "admin/task_list.html",
        {
            "tasks": tasks,
            "projects": Project.objects.order_by("name"),
            "status_choices": Task.Status.choices,
            "priority_choices": Task.Priority.choices,
            "query": query,
            "project_filter": project_filter,
            "status_filter": status_filter,
            "priority_filter": priority_filter,
            "overdue_filter": overdue_filter,
        },
    )


@admin_required
def admin_task_create(request):
    """Create a task and assign it to a member of the selected project."""
    initial = {}
    project_param = request.GET.get("project")
    if project_param:
        initial["project"] = project_param

    form = AdminTaskForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.created_by = request.user
        task.save()
        logger.info(
            "Admin '%s' created task #%s '%s' assigned to '%s'.",
            request.user.username,
            task.pk,
            task.title,
            task.assigned_to.username,
        )
        messages.success(request, f"Task '{task.title}' created and assigned.")
        return redirect("tasks:admin_task_list")

    return render(
        request,
        "admin/task_form.html",
        {
            "form": form,
            "page_title": "Create Task",
            "submit_label": "Create Task",
        },
    )


@admin_required
def admin_task_edit(request, task_id):
    """Edit an existing task's details, assignment, status, or deadline."""
    task = get_object_or_404(Task, pk=task_id)
    form = AdminTaskForm(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        logger.info(
            "Admin '%s' updated task #%s '%s'.",
            request.user.username,
            updated.pk,
            updated.title,
        )
        messages.success(request, f"Task '{updated.title}' updated.")
        return redirect("tasks:admin_task_list")

    return render(
        request,
        "admin/task_form.html",
        {
            "form": form,
            "task": task,
            "page_title": f"Edit Task: {task.title}",
            "submit_label": "Save Changes",
        },
    )


@admin_required
def admin_task_delete(request, task_id):
    """Confirm and delete a task."""
    task = get_object_or_404(Task, pk=task_id)
    if request.method == "POST":
        title = task.title
        tid = task.pk
        task.delete()
        logger.info(
            "Admin '%s' deleted task #%s '%s'.",
            request.user.username,
            tid,
            title,
        )
        messages.success(request, f"Task '{title}' has been deleted.")
        return redirect("tasks:admin_task_list")

    return render(
        request,
        "admin/task_confirm_delete.html",
        {"task": task},
    )


@regular_user_required
def user_dashboard(request):
    """Display personal project and task metrics for the logged-in regular user."""
    user_tasks = Task.objects.filter(assigned_to=request.user).select_related("project")
    assigned_projects_count = ProjectMembership.objects.filter(
        user=request.user
    ).count()

    context = {
        "assigned_projects_count": assigned_projects_count,
        "total_tasks_count": user_tasks.count(),
        "pending_tasks_count": user_tasks.filter(
            status=Task.Status.NOT_STARTED
        ).count(),
        "in_progress_tasks_count": user_tasks.filter(
            status=Task.Status.IN_PROGRESS
        ).count(),
        "completed_tasks_count": user_tasks.filter(
            status=Task.Status.COMPLETED
        ).count(),
        "upcoming_tasks": user_tasks.exclude(status=Task.Status.COMPLETED).order_by(
            "deadline"
        )[:6],
    }
    return render(request, "user/dashboard.html", context)


@regular_user_required
def user_task_list(request):
    """Display tasks assigned to the logged-in user with status update controls."""
    status_filter = request.GET.get("status", "").strip()
    project_filter = request.GET.get("project", "").strip()

    tasks = (
        Task.objects.filter(assigned_to=request.user)
        .select_related("project")
        .order_by("deadline", "-created_at")
    )

    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if project_filter:
        tasks = tasks.filter(project_id=project_filter)

    assigned_projects = Project.objects.filter(
        memberships__user=request.user
    ).distinct().order_by("name")

    return render(
        request,
        "user/task_list.html",
        {
            "tasks": tasks,
            "assigned_projects": assigned_projects,
            "status_choices": Task.Status.choices,
            "status_filter": status_filter,
            "project_filter": project_filter,
        },
    )


@require_POST
@regular_user_required
def user_task_update_status(request, task_id):
    """Allow a regular user to update the status of their own assigned task."""
    task = get_object_or_404(Task, pk=task_id)
    if task.assigned_to_id != request.user.pk:
        logger.warning(
            "Unauthorized task update attempt by user '%s' on task #%s.",
            request.user.username,
            task.pk,
        )
        raise PermissionDenied("You can only update your own assigned tasks.")

    form = UserTaskStatusForm(request.POST, instance=task)
    if form.is_valid():
        updated = form.save(commit=False)
        updated.save(update_fields=["status", "updated_at"])
        logger.info(
            "User '%s' updated task #%s status to '%s'.",
            request.user.username,
            task.pk,
            updated.status,
        )
        messages.success(
            request,
            f"Task '{task.title}' status updated to {task.get_status_display()}.",
        )
    else:
        messages.error(request, "Invalid task status selected.")

    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("tasks:user_task_list")
