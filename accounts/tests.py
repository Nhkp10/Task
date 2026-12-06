from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountsAuthAndUserManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin1",
            password="StrongAdminPassword123!",
            is_staff=True,
            is_superuser=True,
        )
        self.regular_user = User.objects.create_user(
            username="member1",
            password="StrongUserPassword123!",
            is_staff=False,
        )

    def test_no_self_registration_route(self):
        for path in ("/register/", "/signup/", "/accounts/register/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404)

    def test_admin_login_redirects_to_admin_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "admin1", "password": "StrongAdminPassword123!"},
        )
        self.assertRedirects(response, reverse("tasks:admin_dashboard"))

    def test_regular_user_login_redirects_to_user_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "member1", "password": "StrongUserPassword123!"},
        )
        self.assertRedirects(response, reverse("tasks:user_dashboard"))

    def test_inactive_user_cannot_login(self):
        self.regular_user.is_active = False
        self.regular_user.save()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "member1", "password": "StrongUserPassword123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_regular_user_cannot_access_admin_user_management(self):
        self.client.force_login(self.regular_user)
        admin_urls = [
            reverse("accounts:admin_user_list"),
            reverse("accounts:admin_user_create"),
            reverse("accounts:admin_user_detail", args=[self.admin.pk]),
            reverse("accounts:admin_user_edit", args=[self.admin.pk]),
            reverse("accounts:admin_user_reset_password", args=[self.admin.pk]),
            reverse("accounts:admin_user_delete", args=[self.admin.pk]),
        ]
        for url in admin_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 403)

        post_response = self.client.post(
            reverse("accounts:admin_user_create"),
            {
                "username": "hacker",
                "role": "ADMIN",
                "password": "StrongPassword999!",
                "confirm_password": "StrongPassword999!",
            },
        )
        self.assertEqual(post_response.status_code, 403)
        self.assertFalse(User.objects.filter(username="hacker").exists())

    def test_admin_can_create_edit_reset_toggle_and_delete_user(self):
        self.client.force_login(self.admin)

        create_resp = self.client.post(
            reverse("accounts:admin_user_create"),
            {
                "username": "newdev",
                "first_name": "New",
                "last_name": "Dev",
                "email": "newdev@example.com",
                "role": "USER",
                "is_active": True,
                "password": "InitialPassWord123!",
                "confirm_password": "InitialPassWord123!",
            },
        )
        self.assertRedirects(create_resp, reverse("accounts:admin_user_list"))
        created = User.objects.get(username="newdev")
        self.assertFalse(created.is_staff)
        self.assertTrue(created.check_password("InitialPassWord123!"))

        # Reset password
        reset_resp = self.client.post(
            reverse("accounts:admin_user_reset_password", args=[created.pk]),
            {
                "new_password1": "UpdatedPassWord456!",
                "new_password2": "UpdatedPassWord456!",
            },
        )
        self.assertRedirects(
            reset_resp, reverse("accounts:admin_user_detail", args=[created.pk])
        )
        created.refresh_from_db()
        self.assertTrue(created.check_password("UpdatedPassWord456!"))

        # Deactivate & reactivate
        self.client.post(reverse("accounts:admin_user_toggle_active", args=[created.pk]))
        created.refresh_from_db()
        self.assertFalse(created.is_active)

        # Delete user
        del_resp = self.client.post(
            reverse("accounts:admin_user_delete", args=[created.pk])
        )
        self.assertRedirects(del_resp, reverse("accounts:admin_user_list"))
        self.assertFalse(User.objects.filter(pk=created.pk).exists())

    def test_user_can_change_own_password(self):
        self.client.force_login(self.regular_user)
        resp = self.client.post(
            reverse("accounts:change_password"),
            {
                "old_password": "StrongUserPassword123!",
                "new_password1": "EvenStrongerPass789!",
                "new_password2": "EvenStrongerPass789!",
            },
        )
        self.assertRedirects(resp, reverse("accounts:change_password"))
        self.regular_user.refresh_from_db()
        self.assertTrue(self.regular_user.check_password("EvenStrongerPass789!"))
