from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from manje.models import UserProfile, Series

User = get_user_model()


class CreatorDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        # create a reader user
        self.reader = User.objects.create_user(username='reader1', password='pass')
        # ensure profile exists and role is reader
        self.reader_profile = getattr(self.reader, 'userprofile')
        self.reader_profile.role = self.reader_profile.ROLE_READER
        self.reader_profile.save()

        # create a creator user
        self.creator = User.objects.create_user(username='creator1', password='pass')
        self.creator_profile = getattr(self.creator, 'userprofile')
        self.creator_profile.role = self.creator_profile.ROLE_CREATOR
        self.creator_profile.display_name = 'Creator One'
        self.creator_profile.save()

        # create a sample series owned by creator
        self.series = Series.objects.create(title='Creator Series', author=self.creator, status=Series.STATUS_DRAFT)

    def test_unauthenticated_redirects_to_login(self):
        url = reverse('manje:creator_dashboard')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_reader_forbidden(self):
        self.client.login(username='reader1', password='pass')
        url = reverse('manje:creator_dashboard')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 403)

    def test_creator_sees_dashboard(self):
        self.client.login(username='creator1', password='pass')
        url = reverse('manje:creator_dashboard')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Dashboard')
        self.assertContains(resp, 'Creator Series')

    def test_toggle_publish(self):
        self.client.login(username='creator1', password='pass')
        toggle_url = reverse('manje:toggle_publish', args=[self.series.pk])
        resp = self.client.post(toggle_url, follow=True)
        self.series.refresh_from_db()
        self.assertEqual(self.series.status, Series.STATUS_PUBLISHED)
        # toggle back
        resp = self.client.post(toggle_url, follow=True)
        self.series.refresh_from_db()
        self.assertEqual(self.series.status, Series.STATUS_DRAFT)

    def test_creator_login_redirects_to_dashboard(self):
        # use POST to the login view to exercise CustomLoginView
        login_url = reverse('login')
        resp = self.client.post(login_url, {'username': 'creator1', 'password': 'pass'})
        # Should redirect to creator dashboard
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('manje:creator_dashboard'), resp['Location'])

    def test_reader_login_goes_to_series_list(self):
        login_url = reverse('login')
        resp = self.client.post(login_url, {'username': 'reader1', 'password': 'pass'})
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('manje:series_list'), resp['Location'])
