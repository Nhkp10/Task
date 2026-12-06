from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from projects.models import Project, ProjectMembership
from tasks.models import Task

User = get_user_model()


class TaskManagementAndSecurityTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin1",
            password="StrongAdminPassword123!",
            is_staff=True,
            is_superuser=True,
        )
        self.alice = User.objects.create_user(
            username="alice",
            password="StrongUserPassword123!",
        )
        self.bob = User.objects.create_user(
            username="bob",
            password="StrongUserPassword123!",
        )
        self.today = date.today()
        self.project = Project.objects.create(
            name="Platform Migration",
            description="Migrate services",
            start_date=self.today - timedelta(days=5),
            deadline=self.today + timedelta(days=15),
            created_by=self.admin,
        )
        ProjectMembership.objects.create(project=self.project, user=self.alice)

    def test_prevent_task_assignment_to_non_member_at_model_and_view(self):
        # Model-level enforcement
        with self.assertRaises(ValidationError):
            Task.objects.create(
                title="Illegal Assignment",
                project=self.project,
                assigned_to=self.bob,
                deadline=self.today + timedelta(days=3),
                created_by=self.admin,
            )

        # View/Form-level enforcement
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("tasks:admin_task_create"),
            {
                "project": self.project.pk,
                "assigned_to": self.bob.pk,
                "title": "Blocked Task",
                "description": "Should fail",
                "priority": Task.Priority.HIGH,
                "status": Task.Status.NOT_STARTED,
                "deadline": (self.today + timedelta(days=4)).isoformat(),
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Task.objects.filter(title="Blocked Task").exists())

    def test_admin_can_create_assign_and_track_task(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("tasks:admin_task_create"),
            {
                "project": self.project.pk,
                "assigned_to": self.alice.pk,
                "title": "Configure PostgreSQL",
                "description": "Set up production schema",
                "priority": Task.Priority.HIGH,
                "status": Task.Status.NOT_STARTED,
                "deadline": (self.today + timedelta(days=5)).isoformat(),
            },
        )
        self.assertRedirects(resp, reverse("tasks:admin_task_list"))
        task = Task.objects.get(title="Configure PostgreSQL")
        self.assertEqual(task.assigned_to, self.alice)
        self.assertEqual(task.created_by, self.admin)

    def test_user_task_visibility_status_update_and_admin_reflection(self):
        ProjectMembership.objects.create(project=self.project, user=self.bob)
        alice_task = Task.objects.create(
            title="Alice Task",
            project=self.project,
            assigned_to=self.alice,
            priority=Task.Priority.MEDIUM,
            deadline=self.today + timedelta(days=2),
            created_by=self.admin,
        )
        bob_task = Task.objects.create(
            title="Bob Secret Task",
            project=self.project,
            assigned_to=self.bob,
            priority=Task.Priority.LOW,
            deadline=self.today - timedelta(days=1),
            created_by=self.admin,
        )

        # Alice sees only her own task
        self.client.force_login(self.alice)
        list_resp = self.client.get(reverse("tasks:user_task_list"))
        self.assertContains(list_resp, "Alice Task")
        self.assertNotContains(list_resp, "Bob Secret Task")

        # Alice cannot update Bob's task
        forbidden_resp = self.client.post(
            reverse("tasks:user_task_update_status", args=[bob_task.pk]),
            {"status": Task.Status.COMPLETED},
        )
        self.assertEqual(forbidden_resp.status_code, 403)
        bob_task.refresh_from_db()
        self.assertEqual(bob_task.status, Task.Status.NOT_STARTED)

        # Alice updates her own task status (attempting to tamper with deadline is ignored)
        update_resp = self.client.post(
            reverse("tasks:user_task_update_status", args=[alice_task.pk]),
            {
                "status": Task.Status.COMPLETED,
                "deadline": (self.today + timedelta(days=99)).isoformat(),
            },
        )
        self.assertRedirects(update_resp, reverse("tasks:user_task_list"))
        alice_task.refresh_from_db()
        self.assertEqual(alice_task.status, Task.Status.COMPLETED)
        self.assertEqual(alice_task.deadline, self.today + timedelta(days=2))

        # Admin dashboard reflects Alice's completed task and Bob's overdue task
        self.client.force_login(self.admin)
        dash_resp = self.client.get(reverse("tasks:admin_dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual(dash_resp.context["completed_count"], 1)
        self.assertEqual(dash_resp.context["overdue_count"], 1)

    def test_regular_user_cannot_access_admin_task_or_dashboard_urls(self):
        task = Task.objects.create(
            title="Protected Task",
            project=self.project,
            assigned_to=self.alice,
            deadline=self.today + timedelta(days=3),
            created_by=self.admin,
        )
        self.client.force_login(self.alice)
        for url in (
            reverse("tasks:admin_dashboard"),
            reverse("tasks:admin_task_list"),
            reverse("tasks:admin_task_create"),
            reverse("tasks:admin_task_edit", args=[task.pk]),
            reverse("tasks:admin_task_delete", args=[task.pk]),
            reverse("projects:admin_project_members_json", args=[self.project.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_unauthenticated_user_redirected_to_login(self):
        for url in (
            reverse("tasks:admin_dashboard"),
            reverse("tasks:user_dashboard"),
            reverse("projects:user_project_list"),
            reverse("tasks:user_task_list"),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("accounts:login"), resp["Location"])

    def test_health_check_endpoint(self):
        resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 200)
        self.assertJSONEqual(resp.content, {"status": "ok", "database": "ok"})
