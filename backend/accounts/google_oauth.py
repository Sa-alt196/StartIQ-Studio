"""Google authorization-code flow; never trust an unverified email or ID token."""
import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode

import httpx
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import HttpResponseRedirect, JsonResponse
from django.views.decorators.http import require_GET

from .models import GoogleIdentity
from .views import issue_login

AUTHORIZATION_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'
JWKS_URL = 'https://www.googleapis.com/oauth2/v3/certs'
SESSION_KEY = 'startiq_google_oauth'
FLOW_TTL = 600


class OAuthFailure(Exception):
    pass


class ExistingAccount(OAuthFailure):
    pass


def configured():
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


def no_store(response):
    response['Cache-Control'] = 'no-store'
    response['Referrer-Policy'] = 'no-referrer'
    return response


def return_to_app(result):
    # A fixed, operator-configured destination; never accept a user-supplied next URL.
    return no_store(HttpResponseRedirect(settings.FRONTEND_URL + '?' + urlencode({'google': result})))


@require_GET
def status(request):
    return no_store(JsonResponse({'enabled': configured()}))


@require_GET
def start(request):
    if not configured():
        return return_to_app('unavailable')
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
    request.session[SESSION_KEY] = {'state': state, 'nonce': nonce, 'verifier': verifier, 'created': time.time()}
    url = AUTHORIZATION_URL + '?' + urlencode({
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'nonce': nonce,
        'code_challenge': challenge,
        'code_challenge_method': 'S256',
        'prompt': 'select_account',
    })
    return no_store(HttpResponseRedirect(url))


def verify_id_token(encoded, nonce):
    """Verify signature using Google's HTTPS JWKS and all required OIDC claims."""
    if not isinstance(encoded, str) or len(encoded) > 16000:
        raise OAuthFailure()
    header = jwt.get_unverified_header(encoded)
    if header.get('alg') != 'RS256' or not isinstance(header.get('kid'), str):
        raise OAuthFailure()
    response = httpx.get(JWKS_URL, timeout=10.0)
    response.raise_for_status()
    keys = response.json()['keys']
    key = next((item for item in keys if item.get('kid') == header['kid'] and item.get('kty') == 'RSA'), None)
    if key is None:
        raise OAuthFailure()
    public_key = jwt.PyJWK.from_dict(key, algorithm='RS256').key
    claims = jwt.decode(
        encoded, public_key, algorithms=['RS256'],
        audience=settings.GOOGLE_CLIENT_ID,
        issuer=['https://accounts.google.com', 'accounts.google.com'],
        options={'require': ['iss', 'aud', 'exp', 'iat', 'sub', 'nonce']},
        leeway=30,
    )
    if not isinstance(claims.get('nonce'), str) or not secrets.compare_digest(claims['nonce'].encode(), nonce.encode()):
        raise OAuthFailure()
    aud = claims['aud']
    if (isinstance(aud, list) and len(aud) > 1) or 'azp' in claims:
        if claims.get('azp') != settings.GOOGLE_CLIENT_ID:
            raise OAuthFailure()
    if not isinstance(claims['sub'], str) or not 1 <= len(claims['sub']) <= 255:
        raise OAuthFailure()
    if claims.get('email_verified') is not True:
        raise OAuthFailure()
    email = claims.get('email')
    if not isinstance(email, str) or len(email) > 254:
        raise OAuthFailure()
    validate_email(email)
    return claims


def exchange_code(code, flow):
    response = httpx.post(TOKEN_URL, data={
        'code': code,
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code',
        'code_verifier': flow['verifier'],
    }, timeout=10.0)
    response.raise_for_status()
    return verify_id_token(response.json()['id_token'], flow['nonce'])


def resolve_user(claims):
    User = get_user_model()
    subject = claims['sub']
    email = claims['email']
    with transaction.atomic():
        identity = GoogleIdentity.objects.select_related('user').filter(subject=subject).first()
        if identity:
            if not identity.user.is_active:
                raise OAuthFailure()
            return identity.user
        # Never merge accounts by email: someone could register an unverified email locally.
        if User.objects.filter(email__iexact=email).exists():
            raise ExistingAccount()
        username = 'google_' + secrets.token_hex(16)
        user = User.objects.create_user(username=username, email=email, password=None)
        GoogleIdentity.objects.create(subject=subject, user=user)
        return user


@require_GET
def callback(request):
    flow = request.session.pop(SESSION_KEY, None)
    state = request.GET.get('state', '')
    if not configured():
        return return_to_app('unavailable')
    if not flow or not state or not secrets.compare_digest(state.encode(), flow['state'].encode()) or time.time() - flow['created'] > FLOW_TTL:
        return return_to_app('invalid_state')
    if request.GET.get('error'):
        return return_to_app('cancelled')
    code = request.GET.get('code', '')
    if not code or len(code) > 4096:
        return return_to_app('failed')
    try:
        claims = exchange_code(code, flow)
        user = resolve_user(claims)
    except ExistingAccount:
        return return_to_app('existing_account')
    except (OAuthFailure, httpx.HTTPError, jwt.PyJWTError, ValidationError, IntegrityError, ValueError, TypeError, KeyError):
        # Do not expose provider tokens, codes or internal exceptions to the browser.
        return return_to_app('failed')
    request.session.cycle_key()
    return issue_login(request, user, response=return_to_app('success'))
