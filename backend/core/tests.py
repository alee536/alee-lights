from datetime import date, timedelta
from decimal import Decimal
import os
from unittest.mock import patch

from django.core import mail
from django.contrib.auth import authenticate, get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import AdminNotification, ContactInquiry, Product, ProductImage, Quote, QuoteItem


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

    def test_public_header_and_footer_use_brand_assets(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'images/alee-lights-ald-icon.png')
        self.assertContains(response, 'images/alee-lights-logo-light.png')
        self.assertContains(response, 'images/alee-lights-logo-dark.png')
        self.assertContains(response, f'{timezone.localtime().year} AleeLights. All rights reserved.')

    def test_admin_branding_uses_dark_header_logo(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'images/alee-lights-logo-dark.png')

    def test_admin_login_uses_custom_readable_styles(self):
        response = self.client.get(reverse('admin:login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="login-form"')
        self.assertContains(response, 'css/admin.css')

    def test_product_admin_can_edit_package_prices_and_images(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin:core_product_add'))

        self.assertEqual(response.status_code, 200)
        for field in ('price_3days', 'price_5days', 'price_7days', 'price_10days', 'image'):
            self.assertContains(response, f'name="{field}"')

        from django.contrib import admin

        product_admin = admin.site._registry[Product]
        self.assertIn('price_3days', product_admin.list_editable)
        self.assertIn('price_5days', product_admin.list_editable)
        self.assertIn('price_7days', product_admin.list_editable)
        self.assertIn('price_10days', product_admin.list_editable)
        self.assertEqual(product_admin.inlines[0].model, ProductImage)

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


class AdminPasswordResetTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='Alee',
            email='admin@example.com',
            password='old-strong-password-123!',
        )
        self.url = reverse('reset_admin_password')
        self.token = 'test-reset-token-with-sufficient-entropy'

    def post_reset(self, **overrides):
        data = {
            'token': self.token,
            'password': 'new-strong-password-456!',
            'password_confirmation': 'new-strong-password-456!',
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    @patch.dict(os.environ, {'ADMIN_PASSWORD_RESET_TOKEN': 'test-reset-token-with-sufficient-entropy'})
    def test_reset_changes_only_the_existing_admin_password_once(self):
        response = self.post_reset()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('new-strong-password-456!'))
        self.assertIsNotNone(authenticate(username='Alee', password='new-strong-password-456!'))

        repeated_response = self.post_reset()
        self.assertEqual(repeated_response.status_code, 409)

    @patch.dict(os.environ, {'ADMIN_PASSWORD_RESET_TOKEN': 'test-reset-token-with-sufficient-entropy'})
    def test_reset_creates_admin_if_missing(self):
        self.user.delete()

        response = self.post_reset()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        admin = get_user_model().objects.get(username='Alee')
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password('new-strong-password-456!'))

    @patch.dict(os.environ, {'ADMIN_PASSWORD_RESET_TOKEN': 'test-reset-token-with-sufficient-entropy'})
    def test_reset_rejects_mismatched_confirmation_without_changing_password(self):
        response = self.post_reset(password_confirmation='different-password-789!')

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('old-strong-password-123!'))

    def test_reset_is_disabled_without_render_token(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.post_reset()

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['error'], 'Password reset is not enabled on this service.')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('old-strong-password-123!'))

    @patch.dict(os.environ, {'ADMIN_PASSWORD_RESET_TOKEN': 'different-configured-token'})
    def test_reset_rejects_token_that_does_not_match_render_value(self):
        response = self.post_reset()

        self.assertEqual(response.status_code, 403)
        self.assertIn('does not match', response.json()['error'])


class AdminNotificationTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='notifications-admin',
            email='notifications@example.com',
            password='test-password-123!',
        )

    def test_new_inquiry_creates_notification_and_bell_status(self):
        inquiry = ContactInquiry.objects.create(
            full_name='New Customer',
            email='customer@example.com',
            phone='03001234567',
            event_date=date.today() + timedelta(days=14),
            event_type='wedding',
            rental_duration='5days',
        )
        notification = AdminNotification.objects.get(user=self.admin_user, inquiry=inquiry)
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin_notification_status'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['unread_count'], 1)
        self.assertEqual(response.json()['notifications'][0]['name'], 'New Customer')
        self.assertEqual(response.json()['notifications'][0]['url'], reverse(
            'open_admin_notification',
            args=[notification.pk],
        ))

    def test_opening_notification_marks_it_read_and_opens_inquiry(self):
        inquiry = ContactInquiry.objects.create(
            full_name='New Customer',
            email='customer@example.com',
            phone='03001234567',
            event_date=date.today() + timedelta(days=14),
            event_type='wedding',
            rental_duration='5days',
        )
        notification = AdminNotification.objects.get(user=self.admin_user, inquiry=inquiry)
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('open_admin_notification', args=[notification.pk]))

        self.assertRedirects(
            response,
            reverse('admin:core_contactinquiry_change', args=[inquiry.pk]),
        )
        notification.refresh_from_db()
        self.assertIsNotNone(notification.read_at)


class QuoteAdminTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='quote-admin',
            email='quote@example.com',
            password='test-password-123!',
        )
        self.inquiry = ContactInquiry.objects.create(
            full_name='Quote Customer',
            email='customer@example.com',
            phone='03001234567',
            event_date=date.today() + timedelta(days=14),
            event_type='wedding',
            rental_duration='5days',
        )
        self.quote = Quote.objects.create(
            inquiry=self.inquiry,
            event_location='Bahria Town, Lahore',
            discount_amount=Decimal('100.00'),
            tax_rate=Decimal('5.00'),
        )
        QuoteItem.objects.create(
            quote=self.quote,
            name='Garden lighting package',
            description='Warm LED string lights and setup.',
            quantity=Decimal('2.00'),
            unit_price=Decimal('1250.00'),
        )
        self.client.force_login(self.admin_user)

    def test_quote_totals_include_discount_and_optional_tax(self):
        self.assertEqual(self.quote.subtotal, Decimal('2500.00'))
        self.assertEqual(self.quote.tax_amount, Decimal('120.00'))
        self.assertEqual(self.quote.total, Decimal('2520.00'))

    def test_quote_pdf_download_is_admin_protected_and_valid(self):
        response = self.client.get(reverse('admin:core_quote_pdf', args=[self.quote.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('.pdf', response['Content-Disposition'])
        self.assertTrue(b''.join(response.streaming_content).startswith(b'%PDF'))

    def test_quote_admin_displays_pdf_action_and_email_setup_notice(self):
        response = self.client.get(reverse('admin:core_quote_change', args=[self.quote.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Download quote PDF')
        self.assertContains(response, 'Email quote')
        self.assertContains(response, 'setup pending')
        self.assertContains(response, 'Bahria Town, Lahore')
