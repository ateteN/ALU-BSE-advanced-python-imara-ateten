from django.urls import reverse
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework import status
from accounts.models import User, AuditLog
from .models import Merchant


class ThrottleSafeAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()
        super().setUp()


class MerchantCreateTests(ThrottleSafeAPITestCase):
    def test_anonymous_can_create_merchant(self):
        resp = self.client.post(reverse('merchant-create'), {
            'name': 'Kigali Fresh Produce',
            'registration_number': 'RDB-001',
            'contact_email': 'kfp@example.com',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Merchant.objects.count(), 1)

    def test_create_rejects_missing_fields(self):
        resp = self.client.post(reverse('merchant-create'), {'name': 'Incomplete Co'})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class MerchantDetailIDORTests(ThrottleSafeAPITestCase):

    def setUp(self):
        super().setUp()
        self.merchant = Merchant.objects.create(
            name='Huye Hardware', registration_number='RDB-777', contact_email='owner@huye.test'
        )
        self.owner_user = User.objects.create_user(
            username='huye_owner', email='owner@huye.test', password='strongpass123', role='merchant'
        )
        self.other_merchant_user = User.objects.create_user(
            username='other_merchant', email='someone-else@example.com', password='strongpass123', role='merchant'
        )
        self.lender = User.objects.create_user(
            username='lender_x', email='lx@imara.test', password='strongpass123', role='lender_partner'
        )
        self.admin = User.objects.create_user(
            username='admin_x', email='ax@imara.test', password='strongpass123', role='compliance_admin'
        )

    def _token_for(self, username):
        resp = self.client.post(reverse('auth-token'), {'username': username, 'password': 'strongpass123'})
        return resp.data['access']

    def test_anonymous_cannot_see_contact_email(self):
        resp = self.client.get(reverse('merchant-detail', args=[self.merchant.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertNotIn('contact_email', resp.data)
        self.assertNotIn('registration_number', resp.data)
        self.assertEqual(resp.data['name'], 'Huye Hardware')

    def test_unrelated_merchant_cannot_see_contact_email(self):
        token = self._token_for('other_merchant')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('merchant-detail', args=[self.merchant.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertNotIn('contact_email', resp.data)

    def test_owning_merchant_can_see_contact_email(self):
        token = self._token_for('huye_owner')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('merchant-detail', args=[self.merchant.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['contact_email'], 'owner@huye.test')

    def test_lender_can_see_contact_email(self):
        token = self._token_for('lender_x')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('merchant-detail', args=[self.merchant.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['contact_email'], 'owner@huye.test')

    def test_compliance_admin_can_see_contact_email(self):
        token = self._token_for('admin_x')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('merchant-detail', args=[self.merchant.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['contact_email'], 'owner@huye.test')

    def test_detail_404_for_unknown_id_does_not_leak_existence_info(self):
        resp = self.client.get(reverse('merchant-detail', args=[999999]))
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_sequential_id_enumeration_does_not_leak_emails(self):
        Merchant.objects.create(name='Second Co', registration_number='RDB-2', contact_email='second@example.com')
        Merchant.objects.create(name='Third Co', registration_number='RDB-3', contact_email='third@example.com')
        for merchant in Merchant.objects.all():
            resp = self.client.get(reverse('merchant-detail', args=[merchant.id]))
            self.assertNotIn('contact_email', resp.data)


class MerchantAuditLoggingTests(ThrottleSafeAPITestCase):

    def test_anonymous_create_is_logged(self):
        self.assertEqual(AuditLog.objects.count(), 0)
        resp = self.client.post(reverse('merchant-create'), {
            'name': 'Anon Created Co',
            'registration_number': 'RDB-999',
            'contact_email': 'anon@example.com',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        log = AuditLog.objects.filter(resource='merchant', action='create').first()
        self.assertIsNotNone(
            log, "Anonymous merchant creation must still produce an audit log row. "
                 "If this is None, BUG-03 has regressed."
        )
        self.assertIsNone(log.user)
        self.assertIn('anonymous', log.detail.lower())

    def test_anonymous_read_is_logged(self):
        merchant = Merchant.objects.create(
            name='Read Target', registration_number='RDB-5', contact_email='rt@example.com'
        )
        self.client.get(reverse('merchant-detail', args=[merchant.id]))
        log = AuditLog.objects.filter(resource='merchant', action='read', object_id=str(merchant.id)).first()
        self.assertIsNotNone(log)
        self.assertIsNone(log.user)

    def test_authenticated_create_is_logged_with_user(self):
        user = User.objects.create_user(
            username='staffer', email='staffer@imara.test', password='strongpass123', role='field_staff'
        )
        token_resp = self.client.post(reverse('auth-token'), {'username': 'staffer', 'password': 'strongpass123'})
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token_resp.data["access"]}')
        resp = self.client.post(reverse('merchant-create'), {
            'name': 'Staff Created Co',
            'registration_number': 'RDB-444',
            'contact_email': 'staffcreated@example.com',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        log = AuditLog.objects.filter(resource='merchant', action='create').latest('timestamp')
        self.assertEqual(log.user, user)
        self.assertNotIn('anonymous', log.detail.lower())
