from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from projects.models import Project, ProjectMembership
from tasks.models import Task

User = get_user_model()


class ProjectAndMembershipTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin1",
            password="StrongAdminPassword123!",
            is_staff=True,
            is_superuser=True,
        )
        self.user1 = User.objects.create_user(
            username="alice",
            password="StrongUserPassword123!",
        )
        self.user2 = User.objects.create_user(
            username="bob",
            password="StrongUserPassword123!",
        )
        self.today = date.today()

    def test_admin_can_create_project_and_deadline_validation_works(self):
        self.client.force_login(self.admin)

        bad_resp = self.client.post(
            reverse("projects:admin_project_create"),
            {
                "name": "Invalid Dates",
                "description": "Test",
                "start_date": self.today.isoformat(),
                "deadline": (self.today - timedelta(days=2)).isoformat(),
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(Project.objects.filter(name="Invalid Dates").exists())

        good_resp = self.client.post(
            reverse("projects:admin_project_create"),
            {
                "name": "Internal Portal",
                "description": "Company intranet",
                "start_date": self.today.isoformat(),
                "deadline": (self.today + timedelta(days=14)).isoformat(),
            },
        )
        project = Project.objects.get(name="Internal Portal")
        self.assertRedirects(
            good_resp, reverse("projects:admin_project_detail", args=[project.pk])
        )
        self.assertEqual(project.created_by, self.admin)

    def test_admin_can_add_multiple_members_and_remove_member(self):
        project = Project.objects.create(
            name="Core API",
            start_date=self.today,
            deadline=self.today + timedelta(days=10),
            created_by=self.admin,
        )
        self.client.force_login(self.admin)

        add_resp = self.client.post(
            reverse("projects:admin_project_detail", args=[project.pk]),
            {"users": [self.user1.pk, self.user2.pk]},
        )
        self.assertRedirects(
            add_resp, reverse("projects:admin_project_detail", args=[project.pk])
        )
        self.assertEqual(project.members.count(), 2)

        # Remove user2 (no tasks assigned)
        rem_resp = self.client.post(
            reverse(
                "projects:admin_project_remove_member",
                args=[project.pk, self.user2.pk],
            )
        )
        self.assertRedirects(
            rem_resp, reverse("projects:admin_project_detail", args=[project.pk])
        )
        self.assertFalse(
            ProjectMembership.objects.filter(project=project, user=self.user2).exists()
        )

    def test_cannot_remove_member_who_has_assigned_tasks(self):
        project = Project.objects.create(
            name="Infra",
            start_date=self.today,
            deadline=self.today + timedelta(days=10),
            created_by=self.admin,
        )
        ProjectMembership.objects.create(project=project, user=self.user1)
        Task.objects.create(
            title="Setup DB",
            project=project,
            assigned_to=self.user1,
            deadline=self.today + timedelta(days=3),
            created_by=self.admin,
        )

        self.client.force_login(self.admin)
        self.client.post(
            reverse(
                "projects:admin_project_remove_member",
                args=[project.pk, self.user1.pk],
            )
        )
        self.assertTrue(
            ProjectMembership.objects.filter(project=project, user=self.user1).exists()
        )

    def test_user_project_visibility_and_authorization(self):
        p_assigned = Project.objects.create(
            name="Assigned Project",
            start_date=self.today,
            deadline=self.today + timedelta(days=10),
            created_by=self.admin,
        )
        p_other = Project.objects.create(
            name="Secret Project",
            start_date=self.today,
            deadline=self.today + timedelta(days=10),
            created_by=self.admin,
        )
        ProjectMembership.objects.create(project=p_assigned, user=self.user1)
        ProjectMembership.objects.create(project=p_other, user=self.user2)

        self.client.force_login(self.user1)
        list_resp = self.client.get(reverse("projects:user_project_list"))
        self.assertContains(list_resp, "Assigned Project")
        self.assertNotContains(list_resp, "Secret Project")

        allowed_detail = self.client.get(
            reverse("projects:user_project_detail", args=[p_assigned.pk])
        )
        self.assertEqual(allowed_detail.status_code, 200)

        blocked_detail = self.client.get(
            reverse("projects:user_project_detail", args=[p_other.pk])
        )
        self.assertEqual(blocked_detail.status_code, 403)

        # Regular user cannot access admin project endpoints
        self.assertEqual(
            self.client.get(reverse("projects:admin_project_list")).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                reverse("projects:admin_project_create"),
                {
                    "name": "Unauthorized",
                    "start_date": self.today.isoformat(),
                    "deadline": (self.today + timedelta(days=5)).isoformat(),
                },
            ).status_code,
            403,
        )

    def test_model_clean_rejects_invalid_project_dates(self):
        project = Project(
            name="Bad",
            start_date=self.today,
            deadline=self.today - timedelta(days=1),
        )
        with self.assertRaises(ValidationError):
            project.full_clean()
