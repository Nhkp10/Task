import logging
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

logger = logging.getLogger("task_app")


def is_admin_user(user) -> bool:
    """Return True if the user is authenticated and has administrator privileges."""
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def admin_required(view_func):
    """Restrict view access strictly to authenticated Admin users (403 otherwise)."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_admin_user(request.user):
            logger.warning(
                "Unauthorized admin access attempt by user '%s' to %s",
                request.user.username,
                request.path,
            )
            raise PermissionDenied("Administrator access required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def regular_user_required(view_func):
    """Ensure the user is authenticated; redirects Admins to the Admin Panel."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if is_admin_user(request.user):
            return redirect("tasks:admin_dashboard")
        return view_func(request, *args, **kwargs)

    return _wrapped
