from django import forms
from django.contrib.auth import get_user_model
from django.urls import reverse

from projects.models import Project, ProjectMembership
from tasks.models import Task

User = get_user_model()


class AdminTaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = [
            "project",
            "assigned_to",
            "title",
            "description",
            "priority",
            "status",
            "deadline",
        ]
        widgets = {
            "project": forms.Select(attrs={"class": "form-select"}),
            "assigned_to": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter task title"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Task details and acceptance expectations",
                }
            ),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "deadline": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["project"].queryset = Project.objects.order_by("name")
        self.fields["assigned_to"].widget.attrs["data-members-endpoint"] = reverse(
            "projects:admin_project_members_json", kwargs={"project_id": 0}
        )

        selected_project_id = None
        if self.is_bound:
            selected_project_id = self.data.get("project")
        elif self.instance and self.instance.pk:
            selected_project_id = self.instance.project_id
        elif self.initial.get("project"):
            initial_project = self.initial["project"]
            selected_project_id = (
                initial_project.pk
                if isinstance(initial_project, Project)
                else initial_project
            )

        if selected_project_id:
            try:
                pid = int(selected_project_id)
                self.fields["assigned_to"].queryset = User.objects.filter(
                    project_memberships__project_id=pid
                ).order_by("username")
            except (TypeError, ValueError):
                self.fields["assigned_to"].queryset = User.objects.none()
        else:
            self.fields["assigned_to"].queryset = User.objects.none()

        self.fields["assigned_to"].label_from_instance = (
            lambda u: f"{u.username} ({u.get_full_name()})"
            if u.get_full_name()
            else u.username
        )

    def clean(self):
        cleaned = super().clean()
        project = cleaned.get("project")
        assigned_to = cleaned.get("assigned_to")
        if project and assigned_to:
            if not ProjectMembership.objects.filter(
                project=project, user=assigned_to
            ).exists():
                self.add_error(
                    "assigned_to",
                    "Assigned user must be a member of the selected project.",
                )
        return cleaned


class UserTaskStatusForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["status"]
        widgets = {
            "status": forms.Select(attrs={"class": "form-select form-select-sm"}),
        }
