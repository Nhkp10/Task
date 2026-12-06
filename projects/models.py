from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Project(models.Model):
    """Represents a managed project with start/deadline dates and assigned members."""

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    start_date = models.DateField()
    deadline = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="ProjectMembership",
        related_name="assigned_projects",
    )

    class Meta:
        ordering = ["-created_at", "name"]

    def __str__(self) -> str:
        return f"#{self.pk} - {self.name}" if self.pk else self.name

    def clean(self) -> None:
        super().clean()
        if self.start_date and self.deadline and self.deadline < self.start_date:
            raise ValidationError(
                {"deadline": "Project deadline cannot be earlier than the start date."}
            )

    @property
    def is_overdue(self) -> bool:
        if not self.deadline:
            return False
        if self.deadline >= timezone.localdate():
            return False
        total = self.tasks.count()
        if total == 0:
            return True
        return self.tasks.exclude(status="COMPLETED").exists()

    @property
    def status_label(self) -> str:
        total = self.tasks.count()
        completed = self.tasks.filter(status="COMPLETED").count()
        if total > 0 and completed == total:
            return "Completed"
        if self.is_overdue:
            return "Overdue"
        if self.tasks.filter(status="IN_PROGRESS").exists() or completed > 0:
            return "In Progress"
        return "Active"


class ProjectMembership(models.Model):
    """Associates a user with a project."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="project_memberships",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at", "user__username"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "user"],
                name="unique_project_member",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.username} -> {self.project.name}"
