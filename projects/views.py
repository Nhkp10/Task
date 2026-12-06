import logging

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, regular_user_required
from projects.forms import ProjectForm, ProjectMemberAddForm
from projects.models import Project, ProjectMembership
from tasks.models import Task

User = get_user_model()
logger = logging.getLogger("task_app")


@admin_required
def admin_project_list(request):
    """Display all projects with member and task progress summaries."""
    query = request.GET.get("q", "").strip()
    projects = Project.objects.annotate(
        member_count=Count("memberships", distinct=True),
        total_tasks=Count("tasks", distinct=True),
        completed_tasks=Count(
            "tasks", filter=Q(tasks__status=Task.Status.COMPLETED), distinct=True
        ),
    ).order_by("-created_at", "name")

    if query:
        projects = projects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "admin/project_list.html",
        {"projects": projects, "query": query},
    )


@admin_required
def admin_project_create(request):
    """Create a new project."""
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.full_clean()
        project.save()
        logger.info(
            "Admin '%s' created project #%s '%s'.",
            request.user.username,
            project.pk,
            project.name,
        )
        messages.success(request, f"Project '{project.name}' created successfully.")
        return redirect("projects:admin_project_detail", project_id=project.pk)

    return render(
        request,
        "admin/project_form.html",
        {
            "form": form,
            "page_title": "Create Project",
            "submit_label": "Create Project",
        },
    )


@admin_required
def admin_project_detail(request, project_id):
    """View project details, manage members, and inspect project tasks."""
    project = get_object_or_404(Project, pk=project_id)
    memberships = project.memberships.select_related("user").order_by("user__username")
    tasks = project.tasks.select_related("assigned_to").order_by("deadline", "-created_at")

    member_form = ProjectMemberAddForm(project, request.POST or None)
    if request.method == "POST":
        if member_form.is_valid():
            added_users = member_form.cleaned_data["users"]
            for user in added_users:
                ProjectMembership.objects.get_or_create(project=project, user=user)
            logger.info(
                "Admin '%s' added %d member(s) to project #%s.",
                request.user.username,
                len(added_users),
                project.pk,
            )
            messages.success(
                request,
                f"Added {len(added_users)} member(s) to '{project.name}'.",
            )
            return redirect("projects:admin_project_detail", project_id=project.pk)

    return render(
        request,
        "admin/project_detail.html",
        {
            "project": project,
            "memberships": memberships,
            "tasks": tasks,
            "member_form": member_form,
        },
    )


@admin_required
def admin_project_edit(request, project_id):
    """Edit project details."""
    project = get_object_or_404(Project, pk=project_id)
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        logger.info(
            "Admin '%s' updated project #%s '%s'.",
            request.user.username,
            updated.pk,
            updated.name,
        )
        messages.success(request, f"Project '{updated.name}' updated.")
        return redirect("projects:admin_project_detail", project_id=updated.pk)

    return render(
        request,
        "admin/project_form.html",
        {
            "form": form,
            "project": project,
            "page_title": f"Edit Project: {project.name}",
            "submit_label": "Save Changes",
        },
    )


@admin_required
def admin_project_delete(request, project_id):
    """Confirm and delete a project."""
    project = get_object_or_404(Project, pk=project_id)
    if request.method == "POST":
        name = project.name
        pid = project.pk
        project.delete()
        logger.info(
            "Admin '%s' deleted project #%s '%s'.",
            request.user.username,
            pid,
            name,
        )
        messages.success(request, f"Project '{name}' has been deleted.")
        return redirect("projects:admin_project_list")

    return render(
        request,
        "admin/project_confirm_delete.html",
        {"project": project},
    )


@require_POST
@admin_required
def admin_project_remove_member(request, project_id, user_id):
    """Remove a user from a project if they have no assigned tasks in it."""
    project = get_object_or_404(Project, pk=project_id)
    membership = get_object_or_404(ProjectMembership, project=project, user_id=user_id)
    member = membership.user

    if Task.objects.filter(project=project, assigned_to=member).exists():
        messages.error(
            request,
            f"Cannot remove '{member.username}' while they still have assigned tasks in this project. "
            "Reassign or delete their tasks first.",
        )
        return redirect("projects:admin_project_detail", project_id=project.pk)

    membership.delete()
    logger.info(
        "Admin '%s' removed user '%s' from project #%s.",
        request.user.username,
        member.username,
        project.pk,
    )
    messages.success(
        request, f"Removed '{member.username}' from '{project.name}'."
    )
    return redirect("projects:admin_project_detail", project_id=project.pk)


@admin_required
def admin_project_members_json(request, project_id):
    """Return members of a project as JSON for task assignment dropdown filtering."""
    project = get_object_or_404(Project, pk=project_id)
    members = [
        {
            "id": m.user.pk,
            "username": m.user.username,
            "label": (
                f"{m.user.username} ({m.user.get_full_name()})"
                if m.user.get_full_name()
                else m.user.username
            ),
        }
        for m in project.memberships.select_related("user").order_by("user__username")
    ]
    return JsonResponse({"members": members})


@regular_user_required
def user_project_list(request):
    """List only projects assigned to the logged-in regular user."""
    projects = (
        Project.objects.filter(memberships__user=request.user)
        .distinct()
        .order_by("deadline", "name")
    )
    project_rows = []
    for project in projects:
        user_tasks = project.tasks.filter(assigned_to=request.user).order_by("deadline")
        project_rows.append(
            {
                "project": project,
                "user_tasks": user_tasks,
                "task_count": user_tasks.count(),
                "completed_count": user_tasks.filter(
                    status=Task.Status.COMPLETED
                ).count(),
            }
        )

    return render(
        request,
        "user/project_list.html",
        {"project_rows": project_rows},
    )


@regular_user_required
def user_project_detail(request, project_id):
    """Show details of an assigned project and only the logged-in user's tasks in it."""
    project = get_object_or_404(Project, pk=project_id)
    if not ProjectMembership.objects.filter(project=project, user=request.user).exists():
        raise PermissionDenied("You are not a member of this project.")

    user_tasks = project.tasks.filter(assigned_to=request.user).order_by("deadline")
    return render(
        request,
        "user/project_detail.html",
        {
            "project": project,
            "user_tasks": user_tasks,
            "status_choices": Task.Status.choices,
        },
    )
