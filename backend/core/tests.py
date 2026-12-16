from datetime import date, timedelta
from unittest.mock import patch

from django.core import mail
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import ContactInquiry


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='dashboard-admin',
            email='dashboard@example.com',
            password='test-password-123',
        )

    def test_dashboard_requires_staff_login(self):
        response = self.client.get(reverse('admin:index'))

        self.assertRedirects(
            response,
            f'{reverse("admin:login")}?next={reverse("admin:index")}',
        )

    def test_dashboard_shows_store_summary_and_recent_inquiries(self):
        ContactInquiry.objects.create(
            full_name='Alee Customer',
            email='customer@example.com',
            phone='03001234567',
            event_date=date(2027, 1, 1),
            event_type='wedding',
            rental_duration='3days',
        )
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome back, dashboard-admin')
        self.assertContains(response, 'Customer inquiries')
        self.assertContains(response, 'Alee Customer')
        self.assertContains(response, 'Manage your store')
        self.assertContains(response, 'Inquiries over the last 7 days')

    def test_dashboard_hides_inquiry_data_without_model_permission(self):
        ContactInquiry.objects.create(
            full_name='Private Customer',
            email='private@example.com',
            phone='03001234567',
            event_date=date(2027, 1, 1),
            event_type='wedding',
            rental_duration='3days',
        )
        staff_user = get_user_model().objects.create_user(
            username='limited-staff',
            password='test-password-123',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Customer inquiries')
        self.assertNotContains(response, 'Private Customer')

    def test_health_check_returns_ok_without_authentication(self):
        response = self.client.get('/health/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class ContactInquirySubmissionTests(TestCase):
    def test_valid_quote_is_saved_and_returns_success(self):
        response = self.client.post(reverse('submit_inquiry'), {
            'full_name': 'Test Customer',
            'email': 'customer@example.com',
            'phone': '03001234567',
            'event_date': (date.today() + timedelta(days=10)).isoformat(),
            'event_type': 'wedding',
            'rental_duration': '5days',
            'message': 'Test inquiry',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(ContactInquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    @patch('core.views.EmailMessage.send', side_effect=TimeoutError('SMTP connection timed out'))
    def test_smtp_failure_does_not_fail_quote_submission(self, send_email):
        with self.assertLogs('core.views', level='ERROR'):
            response = self.client.post(reverse('submit_inquiry'), {
                'full_name': 'Test Customer',
                'email': 'customer@example.com',
                'phone': '03001234567',
                'event_date': (date.today() + timedelta(days=10)).isoformat(),
                'event_type': 'wedding',
                'rental_duration': '5days',
                'message': '',
            })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(ContactInquiry.objects.count(), 1)
        send_email.assert_called_once()

    def test_invalid_quote_returns_field_errors_without_saving(self):
        response = self.client.post(reverse('submit_inquiry'), {
            'full_name': 'Test Customer',
            'email': 'invalid-email',
            'phone': '03001234567',
            'event_date': (date.today() + timedelta(days=10)).isoformat(),
            'event_type': 'wedding',
            'rental_duration': '5days',
            'message': '',
        })

        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.json()['errors'])
        self.assertEqual(ContactInquiry.objects.count(), 0)
