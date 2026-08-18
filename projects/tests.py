from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User


class ProfileEditViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='oldname',
            email='user@example.com',
            password='secret123',
        )
        self.client.force_login(self.user)

    def test_user_can_change_username_from_profile_page(self):
        response = self.client.post(reverse('profile_edit'), {
            'username': 'newname',
            'bio': 'Updated bio',
            'linkedin_url': 'https://linkedin.com/in/newname',
        })

        self.assertRedirects(response, reverse('dashboard'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'newname')

    def test_social_user_can_set_password_from_profile_page(self):
        # Simulate social user without usable password
        self.user.set_unusable_password()
        self.user.save()
        self.client.force_login(self.user)
        self.assertFalse(self.user.has_usable_password())


        response = self.client.post(reverse('profile_edit'), {
            'username': 'oldname',
            'bio': 'Developer bio',
            'linkedin_url': '',
            'new_password': 'NewPassword123!',
            'confirm_password': 'NewPassword123!',
        })
        self.assertRedirects(response, reverse('dashboard'))

        # Verify password is updated and user can authenticate via standard login
        self.user.refresh_from_db()
        self.assertTrue(self.user.has_usable_password())
        self.assertTrue(self.user.check_password('NewPassword123!'))

        # Test actual login view with username and new password
        self.client.logout()
        login_response = self.client.post(reverse('login'), {
            'username': 'oldname',
            'password': 'NewPassword123!',
        })
        self.assertRedirects(login_response, reverse('dashboard'))

    def test_profile_edit_password_mismatch_error(self):
        response = self.client.post(reverse('profile_edit'), {
            'username': 'oldname',
            'bio': '',
            'linkedin_url': '',
            'new_password': 'Password123',
            'confirm_password': 'DifferentPassword456',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'confirm_password', 'Passwords do not match.')



class ProjectDeleteViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='owner',
            email='owner@example.com',
            password='secret123',
        )
        self.other_user = User.objects.create_user(
            username='other',
            email='other@example.com',
            password='secret123',
        )
        from projects.models import Project
        self.project = Project.objects.create(
            user=self.user,
            title='Test Project',
            description='Test Description',
            tech_stack='Python, Django',
        )

    def test_project_delete_get_renders_template(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('project_delete', kwargs={'pk': self.project.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'projects/project_confirm_delete.html')
        self.assertContains(response, 'Test Project')

    def test_project_delete_post_deletes_project(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('project_delete', kwargs={'pk': self.project.pk}))
        self.assertRedirects(response, reverse('dashboard'))
        from projects.models import Project
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())

    def test_project_delete_permission_denied_for_other_user(self):
        self.client.force_login(self.other_user)
        response = self.client.get(reverse('project_delete', kwargs={'pk': self.project.pk}))
        self.assertEqual(response.status_code, 403)


class HealthCheckViewTests(TestCase):
    def test_health_check_returns_200_json(self):
        response = self.client.get(reverse('health_check'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy", "service": "DevBook"})


