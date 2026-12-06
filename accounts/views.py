import logging

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, is_admin_user
from accounts.forms import (
    AdminPasswordResetForm,
    AdminUserCreateForm,
    AdminUserUpdateForm,
    LoginForm,
    UserPasswordChangeForm,
)

User = get_user_model()
logger = logging.getLogger("task_app")


def home_redirect(request):
    """Route visitors to login or their role-appropriate dashboard."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if is_admin_user(request.user):
        return redirect("tasks:admin_dashboard")
    return redirect("tasks:user_dashboard")


def login_view(request):
    """Authenticate existing users without exposing self-registration."""
    if request.user.is_authenticated:
        return home_redirect(request)

    next_url = request.POST.get("next") or request.GET.get("next", "")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        logger.info("User '%s' logged in.", user.username)
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return home_redirect(request)

    return render(
        request,
        "authentication/login.html",
        {"form": form, "next": next_url},
    )


@require_POST
@login_required
def logout_view(request):
    """Log out the current user via POST request."""
    username = request.user.username
    logout(request)
    logger.info("User '%s' logged out.", username)
    messages.info(request, "You have been logged out successfully.")
    return redirect("accounts:login")


@login_required
def change_password_view(request):
    """Allow an authenticated user to change their own password."""
    form = UserPasswordChangeForm(user=request.user, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        logger.info("User '%s' changed their password.", user.username)
        messages.success(request, "Your password has been updated.")
        return redirect("accounts:change_password")

    return render(
        request,
        "authentication/change_password.html",
        {
            "form": form,
            "is_admin_panel": is_admin_user(request.user),
        },
    )


@admin_required
def admin_user_list(request):
    """List all registered users with role, status, and project/task counts."""
    query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "").strip()
    status_filter = request.GET.get("status", "").strip()

    users = User.objects.annotate(
        project_count=Count("project_memberships", distinct=True),
        task_count=Count("assigned_tasks", distinct=True),
    ).order_by("username")

    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
        )
    if role_filter == "admin":
        users = users.filter(Q(is_staff=True) | Q(is_superuser=True))
    elif role_filter == "user":
        users = users.filter(is_staff=False, is_superuser=False)

    if status_filter == "active":
        users = users.filter(is_active=True)
    elif status_filter == "inactive":
        users = users.filter(is_active=False)

    return render(
        request,
        "admin/user_list.html",
        {
            "users": users,
            "query": query,
            "role_filter": role_filter,
            "status_filter": status_filter,
        },
    )


@admin_required
def admin_user_create(request):
    """Create a new user account with username, role, and initial password."""
    form = AdminUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        new_user = form.save()
        logger.info(
            "Admin '%s' created user '%s' (staff=%s).",
            request.user.username,
            new_user.username,
            new_user.is_staff,
        )
        messages.success(
            request, f"User account '{new_user.username}' created successfully."
        )
        return redirect("accounts:admin_user_list")

    return render(
        request,
        "admin/user_form.html",
        {"form": form, "page_title": "Create User", "submit_label": "Create User"},
    )


@admin_required
def admin_user_detail(request, user_id):
    """Display user details, assigned projects, and assigned tasks."""
    target_user = get_object_or_404(User, pk=user_id)
    memberships = (
        target_user.project_memberships.select_related("project")
        .order_by("project__name")
    )
    assigned_tasks = target_user.assigned_tasks.select_related("project").order_by(
        "deadline"
    )
    return render(
        request,
        "admin/user_detail.html",
        {
            "target_user": target_user,
            "memberships": memberships,
            "assigned_tasks": assigned_tasks,
        },
    )


@admin_required
def admin_user_edit(request, user_id):
    """Edit user details, role, and active status."""
    target_user = get_object_or_404(User, pk=user_id)
    form = AdminUserUpdateForm(request.POST or None, instance=target_user)
    if request.method == "POST" and form.is_valid():
        if target_user.pk == request.user.pk:
            if not form.cleaned_data["is_active"]:
                form.add_error("is_active", "You cannot deactivate your own account.")
            elif form.cleaned_data["role"] != "ADMIN":
                form.add_error("role", "You cannot remove your own administrator role.")
        if not form.errors:
            updated_user = form.save()
            logger.info(
                "Admin '%s' updated user '%s'.",
                request.user.username,
                updated_user.username,
            )
            messages.success(
                request, f"User '{updated_user.username}' updated successfully."
            )
            return redirect("accounts:admin_user_detail", user_id=updated_user.pk)

    return render(
        request,
        "admin/user_form.html",
        {
            "form": form,
            "target_user": target_user,
            "page_title": f"Edit User: {target_user.username}",
            "submit_label": "Save Changes",
        },
    )


@admin_required
def admin_user_reset_password(request, user_id):
    """Allow an Admin to reset a user's password."""
    target_user = get_object_or_404(User, pk=user_id)
    form = AdminPasswordResetForm(target_user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        logger.info(
            "Admin '%s' reset password for user '%s'.",
            request.user.username,
            target_user.username,
        )
        messages.success(
            request, f"Password for '{target_user.username}' has been reset."
        )
        return redirect("accounts:admin_user_detail", user_id=target_user.pk)

    return render(
        request,
        "admin/user_reset_password.html",
        {"form": form, "target_user": target_user},
    )


@require_POST
@admin_required
def admin_user_toggle_active(request, user_id):
    """Toggle a user's active status."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("accounts:admin_user_list")

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])
    state = "activated" if target_user.is_active else "deactivated"
    logger.info(
        "Admin '%s' %s user '%s'.",
        request.user.username,
        state,
        target_user.username,
    )
    messages.success(request, f"User '{target_user.username}' {state}.")
    return redirect("accounts:admin_user_list")


@admin_required
def admin_user_delete(request, user_id):
    """Confirm and delete a user account."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:admin_user_list")

    if request.method == "POST":
        username = target_user.username
        target_user.delete()
        logger.info("Admin '%s' deleted user '%s'.", request.user.username, username)
        messages.success(request, f"User '{username}' has been deleted.")
        return redirect("accounts:admin_user_list")

    return render(
        request,
        "admin/user_confirm_delete.html",
        {"target_user": target_user},
    )
