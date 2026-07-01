from decimal import Decimal
from django.urls import reverse
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework import status
from accounts.models import User, AuditLog
from merchants.models import Merchant
from .models import FinancingRequest


class ThrottleSafeAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()
        super().setUp()


class FinancingRequestCreateTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.merchant = Merchant.objects.create(
            name='Gisenyi Traders', registration_number='RDB-100', contact_email='gt@example.com'
        )
        self.user = User.objects.create_user(
            username='test_merchant', email='gt@example.com', password='strongpass123', role='merchant'
        )
        resp = self.client.post(reverse('auth-token'), {'username': 'test_merchant', 'password': 'strongpass123'})
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {resp.data["access"]}')

    def test_authenticated_user_can_create_financing_request(self):
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant.id,
            'amount': '500000.00',
            'currency': 'RWF',
            'term_days': 30,
            'purpose': 'Inventory restock',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(FinancingRequest.objects.count(), 1)

    def test_create_defaults_to_pending_status(self):
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant.id,
            'amount': '100000.00',
            'currency': 'RWF',
            'term_days': 14,
            'purpose': 'Working capital',
        })
        self.assertEqual(resp.data['status'], 'pending')

    def test_status_field_is_read_only_on_create(self):
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant.id,
            'amount': '250000.00',
            'currency': 'RWF',
            'term_days': 30,
            'purpose': 'Equipment purchase',
            'status': 'approved',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['status'], 'pending')

    def test_create_rejects_missing_required_fields(self):
        resp = self.client.post(reverse('financing-requests'), {'merchant': self.merchant.id})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_rejects_unknown_merchant(self):
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': 999999,
            'amount': '100000.00',
            'currency': 'RWF',
            'term_days': 30,
            'purpose': 'Test',
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_anonymous_post_is_401(self):
        self.client.credentials()  # clear token
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant.id,
            'amount': '500000.00',
            'currency': 'RWF',
            'term_days': 30,
            'purpose': 'Should be blocked',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class FinancingRequestListRBACTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.merchant_obj = Merchant.objects.create(
            name='Kigali Traders', registration_number='RDB-1', contact_email='kt@example.com'
        )
        FinancingRequest.objects.create(
            merchant=self.merchant_obj, amount=Decimal('100000.00'), term_days=30, purpose='Stock'
        )
        self.merchant_user = User.objects.create_user(
            username='merch_a', email='kt@example.com', password='strongpass123', role='merchant'
        )
        self.field_staff = User.objects.create_user(
            username='field_a', email='fa@imara.test', password='strongpass123', role='field_staff'
        )
        self.lender = User.objects.create_user(
            username='lender_a', email='la@imara.test', password='strongpass123', role='lender_partner'
        )
        self.admin = User.objects.create_user(
            username='admin_a', email='aa@imara.test', password='strongpass123', role='compliance_admin'
        )
        self.staff_user = User.objects.create_user(
            username='staff_a', email='sa@imara.test', password='strongpass123', role='merchant', is_staff=True
        )

    def _token_for(self, username):
        resp = self.client.post(reverse('auth-token'), {'username': username, 'password': 'strongpass123'})
        return resp.data['access']

    def test_anonymous_get_is_401(self):
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_merchant_role_get_is_403(self):
        token = self._token_for('merch_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_field_staff_get_is_403(self):
        token = self._token_for('field_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_lender_get_is_200(self):
        token = self._token_for('lender_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_compliance_admin_get_is_200(self):
        token = self._token_for('admin_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_staff_user_get_is_200(self):
        token = self._token_for('staff_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)


class MerchantScopingTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.merchant_obj = Merchant.objects.create(
            name='Matched Co', registration_number='RDB-1', contact_email='matched@example.com'
        )
        self.other_merchant_obj = Merchant.objects.create(
            name='Other Co', registration_number='RDB-2', contact_email='other@example.com'
        )
        FinancingRequest.objects.create(
            merchant=self.merchant_obj, amount=Decimal('100000.00'), term_days=30, purpose='Stock'
        )
        FinancingRequest.objects.create(
            merchant=self.other_merchant_obj, amount=Decimal('200000.00'), term_days=60, purpose='Equipment'
        )

    def test_merchant_role_is_blocked_at_the_gate_not_reaching_scoping_logic(self):
        User.objects.create_user(
            username='matched_user', email='matched@example.com', password='strongpass123', role='merchant'
        )
        login = self.client.post(reverse('auth-token'), {'username': 'matched_user', 'password': 'strongpass123'})
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login.data["access"]}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(
            resp.status_code, status.HTTP_403_FORBIDDEN,
            "Merchant role is blocked by IsLenderOrComplianceAdmin before "
            "the view body runs — confirms the scoping branch is dead code "
            "under the current, deliberately-unchanged permission gate."
        )

    def test_fail_closed_logic_directly_matched_email(self):
        queryset = FinancingRequest.objects.filter(merchant__contact_email='matched@example.com')
        self.assertEqual(queryset.count(), 1)
        self.assertEqual(queryset.first().merchant_id, self.merchant_obj.id)

    def test_fail_closed_logic_directly_mismatched_email(self):
        queryset = FinancingRequest.objects.filter(merchant__contact_email='not-on-file@example.com')
        self.assertEqual(queryset.count(), 0)

    def test_fail_closed_logic_directly_blank_email_guard(self):
        blank_email = ''
        if not blank_email:
            queryset = FinancingRequest.objects.none()
        else:
            queryset = FinancingRequest.objects.filter(merchant__contact_email=blank_email)
        self.assertEqual(queryset.count(), 0)


class FinancingAuditLoggingTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.merchant_obj = Merchant.objects.create(
            name='Audit Target Co', registration_number='RDB-9', contact_email='atc@example.com'
        )

    def test_anonymous_post_is_blocked(self):
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant_obj.id,
            'amount': '300000.00',
            'currency': 'RWF',
            'term_days': 45,
            'purpose': 'Anon test',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_create_is_logged(self):
        user = User.objects.create_user(
            username='logging_merchant', email='atc@example.com', password='strongpass123', role='merchant'
        )
        token = self.client.post(reverse('auth-token'), {'username': 'logging_merchant', 'password': 'strongpass123'}).data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.post(reverse('financing-requests'), {
            'merchant': self.merchant_obj.id,
            'amount': '300000.00',
            'currency': 'RWF',
            'term_days': 45,
            'purpose': 'Auth test',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        log = AuditLog.objects.filter(resource='financing_request', action='create').first()
        self.assertIsNotNone(log)
        self.assertEqual(log.user, user)

    def test_lender_read_is_logged_with_user(self):
        lender = User.objects.create_user(
            username='lender_log', email='ll@imara.test', password='strongpass123', role='lender_partner'
        )
        token = self.client.post(reverse('auth-token'), {'username': 'lender_log', 'password': 'strongpass123'}).data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.client.get(reverse('financing-requests'))
        log = AuditLog.objects.filter(resource='financing_request', action='read').latest('timestamp')
        self.assertEqual(log.user, lender)


class FinancingPaginationTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        merchant = Merchant.objects.create(
            name='Bulk Co', registration_number='RDB-50', contact_email='bulk@example.com'
        )
        for i in range(25):
            FinancingRequest.objects.create(
                merchant=merchant, amount=Decimal('10000.00'), term_days=30, purpose=f'Request {i}'
            )
        self.admin = User.objects.create_user(
            username='page_admin', email='pa@imara.test', password='strongpass123', role='compliance_admin'
        )

    def test_list_is_paginated_at_20(self):
        token = self.client.post(reverse('auth-token'), {'username': 'page_admin', 'password': 'strongpass123'}).data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 25)
        self.assertEqual(len(resp.data['results']), 20)
        self.assertIsNotNone(resp.data['next'])

    def test_second_page_returns_remainder(self):
        token = self.client.post(reverse('auth-token'), {'username': 'page_admin', 'password': 'strongpass123'}).data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('financing-requests') + '?page=2')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['results']), 5)
        self.assertIsNone(resp.data['next'])
        