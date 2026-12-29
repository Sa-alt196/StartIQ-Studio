"""Offline authentication tests; real Google interactions are mocked."""
import json
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .google_oauth import FLOW_TTL, SESSION_KEY, OAuthFailure, verify_id_token
from .models import GoogleIdentity, LoginGrant
from .views import COOKIE

START = '/api/auth/google/start/'
CALLBACK = '/api/auth/google/callback/'
ME = '/api/auth/me/'
USER = get_user_model()


@override_settings(GOOGLE_CLIENT_ID='test-client', GOOGLE_CLIENT_SECRET='test-secret')
class GoogleOAuthTests(TestCase):
    def start(self, client):
        res = client.get(START)
        self.assertEqual(res.status_code, 302)
        query = parse_qs(urlparse(res.url).query)
        self.assertEqual(query['code_challenge_method'], ['S256'])
        self.assertNotIn('client_secret', query)
        self.assertEqual(query['scope'], ['openid email profile'])
        return query['state'][0]

    def finish(self, client, claims, state=None):
        state = state or self.start(client)
        with patch('accounts.google_oauth.exchange_code', return_value=claims):
            return client.get(CALLBACK, {'state': state, 'code': 'test-code'})

    def test_google_new_account_returning_account_and_logout(self):
        c = Client(enforce_csrf_checks=True)
        claims = {'sub': 'google-123', 'email': 'google@example.com'}
        response = self.finish(c, claims)
        self.assertIn('google=success', response.url)
        self.assertTrue(response.cookies[COOKIE]['httponly'])
        self.assertEqual(c.get(ME).json()['user']['role'], 'user')
        identity = GoogleIdentity.objects.get(subject='google-123')
        self.assertFalse(identity.user.has_usable_password())
        old_token = c.cookies[COOKIE].value
        self.assertIn('google=success', self.finish(c, claims).url)
        self.assertEqual(GoogleIdentity.objects.count(), 1)
        other = Client()
        other.cookies[COOKIE] = old_token
        self.assertEqual(other.get(ME).status_code, 401)
        self.assertEqual(c.get('/api/admin/pending/').status_code, 403)
        cookie = c.cookies[COOKIE].value
        csrf = c.get('/api/auth/csrf/').json()['csrfToken']
        self.assertEqual(c.post('/api/auth/logout/', '{}', content_type='application/json', HTTP_X_CSRFTOKEN=csrf).status_code, 200)
        other.cookies[COOKIE] = cookie
        self.assertEqual(other.get(ME).status_code, 401)

    def test_google_does_not_link_by_email(self):
        local = USER.objects.create_superuser('existing', 'existing@example.com', 'Test-Password-482!')
        c = Client()
        res = self.finish(c, {'sub': 'other-google-id', 'email': local.email.upper()})
        self.assertIn('google=existing_account', res.url)
        self.assertEqual(GoogleIdentity.objects.count(), 0)
        self.assertEqual(c.get(ME).status_code, 401)

    def test_invalid_missing_and_replayed_state(self):
        c = Client()
        with patch('accounts.google_oauth.exchange_code') as exchange:
            self.assertIn('google=invalid_state', c.get(CALLBACK, {'code': 'x', 'state': 'not-started'}).url)
            state = self.start(c)
            self.assertIn('google=invalid_state', c.get(CALLBACK, {'code': 'x', 'state': 'incorrect\u00e9'}).url)
            self.assertIn('google=invalid_state', c.get(CALLBACK, {'code': 'x', 'state': state}).url)
            exchange.assert_not_called()
        state = self.start(c)
        self.assertIn('google=success', self.finish(c, {'sub': 'single', 'email': 'one@example.com'}, state).url)
        self.assertIn('google=invalid_state', c.get(CALLBACK, {'code': 'x', 'state': state}).url)

    def test_expired_flow_and_cancelled_consent(self):
        c = Client()
        state = self.start(c)
        session = c.session
        flow = session[SESSION_KEY]
        flow['created'] -= FLOW_TTL + 1
        session[SESSION_KEY] = flow
        session.save()
        self.assertIn('google=invalid_state', c.get(CALLBACK, {'state': state, 'code': 'x'}).url)
        state = self.start(c)
        self.assertIn('google=cancelled', c.get(CALLBACK, {'state': state, 'error': 'access_denied'}).url)
        self.assertEqual(c.get(ME).status_code, 401)

    def test_google_provider_failure_and_disabled_account(self):
        c = Client()
        state = self.start(c)
        with patch('accounts.google_oauth.exchange_code', side_effect=OAuthFailure):
            res = c.get(CALLBACK, {'state': state, 'code': 'x'})
        self.assertIn('google=failed', res.url)
        user = USER.objects.create_user('inactive', email='inactive@example.com', is_active=False)
        GoogleIdentity.objects.create(user=user, subject='inactive-sub')
        self.assertIn('google=failed', self.finish(c, {'sub': 'inactive-sub', 'email': user.email}).url)
        self.assertEqual(c.get(ME).status_code, 401)

    @override_settings(GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='')
    def test_disabled_integration_leaves_password_login_available(self):
        c = Client()
        self.assertFalse(c.get('/api/auth/google/status/').json()['enabled'])
        self.assertIn('google=unavailable', c.get(START).url)

    def test_real_signature_and_claim_validation_with_mock_jwks(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        jwk['kid'] = 'test-key'
        now = timezone.now()
        claims = {'sub': 'abc', 'iss': 'https://accounts.google.com', 'aud': 'test-client',
                  'iat': now, 'exp': now + timedelta(minutes=5), 'nonce': 'nonce',
                  'email': 'signed@example.com', 'email_verified': True}
        with patch('accounts.google_oauth.httpx.get') as get:
            get.return_value.json.return_value = {'keys': [jwk]}
            make = lambda data: jwt.encode(data, key, algorithm='RS256', headers={'kid': 'test-key'})
            self.assertEqual(verify_id_token(make(claims), 'nonce')['sub'], 'abc')
            for override in [
                {'aud': 'other-client'}, {'iss': 'https://example.com'},
                {'exp': now - timedelta(minutes=5)}, {'nonce': 'wrong'},
                {'email_verified': False}, {'azp': 'different-client'},
            ]:
                with self.subTest(override=override), self.assertRaises((OAuthFailure, jwt.PyJWTError)):
                    verify_id_token(make({**claims, **override}), 'nonce')
            other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            bad = jwt.encode(claims, other_key, algorithm='RS256', headers={'kid': 'test-key'})
            with self.assertRaises(jwt.PyJWTError):
                verify_id_token(bad, 'nonce')


class PasswordRegressionTests(TestCase):
    def setUp(self):
        self.user = USER.objects.create_user('tester', 'tester@example.com', 'Strong-Pass-482!')
        self.client = Client(enforce_csrf_checks=True)

    def login(self):
        csrf = self.client.get('/api/auth/csrf/').json()['csrfToken']
        return self.client.post('/api/auth/login/', json.dumps({'username': 'tester', 'password': 'Strong-Pass-482!'}), content_type='application/json', HTTP_X_CSRFTOKEN=csrf)

    def test_expired_grant(self):
        self.assertEqual(self.login().status_code, 200)
        LoginGrant.objects.filter(user=self.user).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.client.get(ME).status_code, 401)

    def test_expired_and_tampered_jwt(self):
        self.login()
        original = self.client.cookies[COOKIE].value
        claims = jwt.decode(original, settings.SECRET_KEY, algorithms=['HS256'], audience='startiq-web', issuer='startiq')
        claims['exp'] = timezone.now()-timedelta(seconds=1)
        self.client.cookies[COOKIE] = jwt.encode(claims, settings.SECRET_KEY, algorithm='HS256')
        self.assertEqual(self.client.get(ME).status_code, 401)
        self.client.cookies[COOKIE] = original + 'corrupted'
        self.assertEqual(self.client.get(ME).status_code, 401)

    def test_invalid_registration_input(self):
        csrf = self.client.get('/api/auth/csrf/').json()['csrfToken']
        for data in ({}, {'username': 'x', 'email': 'invalid', 'password': '12345678', 'role': 'user'}):
            res = self.client.post('/api/auth/register/', json.dumps(data), content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
            self.assertEqual(res.status_code, 400)
