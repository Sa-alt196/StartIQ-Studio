import json
import uuid
from datetime import timedelta
from functools import wraps
import jwt
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from startups.models import Startup, Technology
from startups.views import serialize
from startups.catalog import catalog
from .models import LoginGrant

User = get_user_model()
COOKIE = 'startiq_access'
TTL = 3600

def error(message, status=400):
    return JsonResponse({'error': message}, status=status)

def payload(request):
    try:
        if len(request.body) > 16000:
            return None
        data = json.loads(request.body)
        return data if isinstance(data, dict) else None
    except (ValueError, UnicodeDecodeError):
        return None

def role(user):
    if user.is_superuser and user.is_staff:
        return 'admin'
    if user.groups.filter(name='Startup owners').exists():
        return 'owner'
    return 'user'

def profile(user):
    return {'id':user.pk, 'username':user.username, 'email':user.email, 'role':role(user)}

def current_grant(request):
    token = request.COOKIES.get(COOKIE)
    if not token:
        return None
    try:
        claims = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'], audience='startiq-web', issuer='startiq', options={'require':['exp','iat','sub','jti']})
        return LoginGrant.objects.select_related('user').filter(jti=uuid.UUID(claims['jti']), user_id=int(claims['sub']), expires_at__gt=timezone.now(), user__is_active=True).first()
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        return None

def protected(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            grant = current_grant(request)
            if not grant:
                return error('Please log in.', 401)
            if roles and role(grant.user) not in roles:
                return error('You do not have permission for this action.', 403)
            request.account_user = grant.user
            return view(request, *args, **kwargs)
        return wrapped
    return decorator

@require_GET
@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({'csrfToken':get_token(request)})

@require_POST
def register(request):
    data = payload(request)
    if data is None:
        return error('Invalid JSON.')
    username, email, password, chosen = (data.get(k, '') for k in ('username','email','password','role'))
    if not all(isinstance(v,str) for v in (username,email,password,chosen)):
        return error('Invalid registration fields.')
    username, email = username.strip(), email.strip()
    if chosen not in ('user','owner'):
        return error('Choose user or startup owner. Administrators cannot self-register.')
    if not username or len(username)>150 or len(email)>254 or not 8<=len(password)<=128:
        return error('Enter a username, valid email and password of 8–128 characters.')
    candidate = User(username=username, email=email)
    try:
        User._meta.get_field('username').run_validators(username)
        validate_email(email)
        validate_password(password, candidate)
    except ValidationError as exc:
        return error(' '.join(exc.messages))
    try:
        with transaction.atomic():
            if User.objects.filter(username__iexact=username).exists():
                return error('Username is unavailable.')
            if User.objects.filter(email__iexact=email).exists():
                return error('Email already registered.')
            user = User.objects.create_user(username=username,email=email.lower(),password=password)
            if chosen == 'owner':
                user.groups.add(Group.objects.get_or_create(name='Startup owners')[0])
    except IntegrityError:
        return error('Username is unavailable.')
    return JsonResponse({'message':'Account created. Please log in.'}, status=201)

@require_POST
def login(request):
    data = payload(request)
    if data is None:
        return error('Invalid JSON.')
    username,password = data.get('username') or data.get('email'),data.get('password')
    if not isinstance(username,str) or not isinstance(password,str) or len(username)>254 or len(password)>128:
        return error('Invalid username or password.', 401)
    identifier = username.strip()
    # Existing usernames take priority. Never pick a user from duplicate emails.
    if '@' in identifier and not User.objects.filter(username=identifier).exists():
        matching = list(User.objects.filter(email__iexact=identifier).values_list('username', flat=True)[:2])
        if len(matching) == 1:
            identifier = matching[0]
    user = authenticate(request,username=identifier,password=password)
    if not user:
        return error('Invalid username or password.', 401)
    request.session.pop('startiq_google_oauth', None)
    return issue_login(request, user)


def issue_login(request, user, response=None):
    """Issue the same revocable StartIQ session for password and Google sign-in."""
    previous = current_grant(request)
    if previous:
        previous.delete()
    now = timezone.now()
    LoginGrant.objects.filter(expires_at__lte=now).delete()
    grant = LoginGrant.objects.create(jti=uuid.uuid4(),user=user,expires_at=now+timedelta(seconds=TTL))
    token = jwt.encode({'sub':str(user.pk),'jti':str(grant.jti),'iat':now,'exp':grant.expires_at,'iss':'startiq','aud':'startiq-web'},settings.SECRET_KEY,algorithm='HS256')
    rotate_token(request)
    csrf_token = get_token(request)
    if response is None:
        response = JsonResponse({'user':profile(user), 'csrfToken':csrf_token})
    response.set_cookie(COOKIE,token,max_age=TTL,httponly=True,secure=settings.AUTH_COOKIE_SECURE,samesite='Lax',path='/api/')
    response['Cache-Control']='no-store'
    return response

@require_POST
def logout(request):
    request.session.pop('startiq_google_oauth', None)
    grant = current_grant(request)
    if grant:
        grant.delete()
    response = JsonResponse({'message':'Logged out.'})
    response.delete_cookie(COOKIE,path='/api/',samesite='Lax')
    response['Cache-Control']='no-store'
    return response

@require_GET
@protected()
def me(request):
    response = JsonResponse({'user':profile(request.account_user)})
    response['Cache-Control']='no-store'
    return response

@require_http_methods(['GET','POST'])
@protected('owner')
def owner_startups(request):
    from startups.profile import save_profile
    user = request.account_user
    if request.method == 'GET':
        rows = Startup.objects.filter(owner=user).defer('logo_data','portfolio_data').prefetch_related('technologies')
        return JsonResponse({'results':[{**serialize(s),'is_verified':s.is_verified} for s in rows], 'technologies':list(Technology.objects.order_by('name').values_list('name',flat=True)), 'catalog':catalog()})
    return save_profile(request)

@require_GET
@protected('admin')
def admin_pending(request):
    return JsonResponse({'results':[{**serialize(s),'owner':s.owner.username if s.owner else None} for s in Startup.objects.filter(is_verified=False).defer('logo_data','portfolio_data').select_related('owner').prefetch_related('technologies')]})

@require_POST
@protected('admin')
def admin_approve(request, pk):
    updated=Startup.objects.filter(pk=pk,is_verified=False).update(is_verified=True)
    if not updated:
        return error('Pending startup not found.',404)
    return JsonResponse({'message':'Startup approved and visible in the public directory.'})
