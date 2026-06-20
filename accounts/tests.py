from django.urls import reverse
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework import status
from .models import User, AuditLog


class ThrottleSafeAPITestCase(APITestCase):

    def setUp(self):
        cache.clear()
        super().setUp()


class RegistrationTests(ThrottleSafeAPITestCase):

    def test_register_success_returns_tokens(self):
        resp = self.client.post(reverse('auth-register'), {
            'username': 'merchant_one',
            'email': 'm1@imara.test',
            'password': 'strongpass123',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', resp.data)
        self.assertIn('refresh', resp.data)
        self.assertEqual(resp.data['user']['role'], 'merchant')

    def test_register_rejects_short_password(self):
        resp = self.client.post(reverse('auth-register'), {
            'username': 'shortpw',
            'email': 's@imara.test',
            'password': 'short',
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_duplicate_username_rejected(self):
        User.objects.create_user(username='dupe', email='a@imara.test', password='strongpass123')
        resp = self.client.post(reverse('auth-register'), {
            'username': 'dupe',
            'email': 'b@imara.test',
            'password': 'strongpass123',
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class RoleEscalationTests(ThrottleSafeAPITestCase):

    def test_self_registration_cannot_set_privileged_role(self):
        resp = self.client.post(reverse('auth-register'), {
            'username': 'attacker',
            'email': 'attacker@imara.test',
            'password': 'strongpass123',
            'role': 'compliance_admin',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            resp.data['user']['role'], 'merchant',
            "Self-registration must never honor a client-supplied role. "
            "If this fails, BUG-01 has regressed."
        )
        created = User.objects.get(username='attacker')
        self.assertEqual(created.role, 'merchant')

    def test_self_registration_cannot_set_lender_role(self):
        resp = self.client.post(reverse('auth-register'), {
            'username': 'attacker2',
            'email': 'attacker2@imara.test',
            'password': 'strongpass123',
            'role': 'lender_partner',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['user']['role'], 'merchant')

    def test_escalated_account_cannot_read_audit_logs(self):
        self.client.post(reverse('auth-register'), {
            'username': 'attacker3',
            'email': 'attacker3@imara.test',
            'password': 'strongpass123',
            'role': 'compliance_admin',
        })
        login_resp = self.client.post(reverse('auth-token'), {
            'username': 'attacker3',
            'password': 'strongpass123',
        })
        token = login_resp.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('audit-logs'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)


class LoginTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(
            username='loginuser', email='l@imara.test', password='strongpass123', role='merchant'
        )

    def test_login_success(self):
        resp = self.client.post(reverse('auth-token'), {
            'username': 'loginuser', 'password': 'strongpass123',
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', resp.data)

    def test_login_wrong_password_is_401(self):
        resp = self.client.post(reverse('auth-token'), {
            'username': 'loginuser', 'password': 'wrongpass',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_unknown_user_is_401(self):
        resp = self.client.post(reverse('auth-token'), {
            'username': 'ghost', 'password': 'whatever123',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_session_login_sets_session(self):
        resp = self.client.post(reverse('auth-session-login'), {
            'username': 'loginuser', 'password': 'strongpass123',
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('_auth_user_id', self.client.session)


class MeEndpointTests(ThrottleSafeAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(
            username='meuser', email='me@imara.test', password='strongpass123', role='field_staff'
        )

    def test_me_requires_authentication(self):
        resp = self.client.get(reverse('auth-me'))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user_with_valid_token(self):
        login_resp = self.client.post(reverse('auth-token'), {
            'username': 'meuser', 'password': 'strongpass123',
        })
        token = login_resp.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('auth-me'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['username'], 'meuser')
        self.assertEqual(resp.data['role'], 'field_staff')

    def test_me_rejects_garbage_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer not-a-real-token')
        resp = self.client.get(reverse('auth-me'))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class LoginThrottleTests(APITestCase):

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        User.objects.create_user(
            username='throttle_target', email='tt@imara.test', password='strongpass123', role='merchant'
        )

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

    def test_repeated_failed_logins_eventually_throttled(self):
        statuses = []
        for _ in range(7):
            resp = self.client.post(reverse('auth-token'), {
                'username': 'throttle_target', 'password': 'wrongpassword',
            })
            statuses.append(resp.status_code)
        self.assertIn(
            status.HTTP_429_TOO_MANY_REQUESTS, statuses,
        )

    def test_throttle_does_not_block_first_few_attempts(self):

        resp = self.client.post(reverse('auth-token'), {
            'username': 'throttle_target', 'password': 'wrongpassword',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_session_login_is_also_throttled(self):
        statuses = []
        for _ in range(7):
            resp = self.client.post(reverse('auth-session-login'), {
                'username': 'throttle_target', 'password': 'wrongpassword',
            })
            statuses.append(resp.status_code)
        self.assertIn(status.HTTP_429_TOO_MANY_REQUESTS, statuses)


class AuditLogAccessTests(ThrottleSafeAPITestCase):

    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_user(
            username='admin1', email='admin1@imara.test', password='strongpass123', role='compliance_admin'
        )
        self.merchant = User.objects.create_user(
            username='merch1', email='merch1@imara.test', password='strongpass123', role='merchant'
        )
        self.lender = User.objects.create_user(
            username='lender1', email='lender1@imara.test', password='strongpass123', role='lender_partner'
        )
        AuditLog.objects.create(user=self.admin, action='read', resource='merchant', detail='seed')

    def _token_for(self, username, password='strongpass123'):
        resp = self.client.post(reverse('auth-token'), {'username': username, 'password': password})
        return resp.data['access']

    def test_anonymous_cannot_read_audit_logs(self):
        resp = self.client.get(reverse('audit-logs'))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_merchant_cannot_read_audit_logs(self):
        token = self._token_for('merch1')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('audit-logs'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_lender_cannot_read_audit_logs(self):
        token = self._token_for('lender1')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('audit-logs'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_compliance_admin_can_read_audit_logs(self):
        token = self._token_for('admin1')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(reverse('audit-logs'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(resp.data), 1)
