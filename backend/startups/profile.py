"""Owner-scoped profile CRUD and access-controlled assets for the local demo."""
from io import BytesIO
from pathlib import PurePath
from PIL import Image, UnidentifiedImageError
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse, HttpResponse, FileResponse, Http404
from django.views.decorators.http import require_GET, require_POST
from accounts.views import error, payload, protected, current_grant, role
from .models import Startup, Technology
from .views import serialize


def read_fields(request):
    if request.content_type == 'multipart/form-data':
        data = request.POST.dict()
        data['technologies'] = request.POST.getlist('technologies')
        return data
    return payload(request)


def logo_bytes(upload):
    if upload.size > 2 * 1024 * 1024:
        raise ValueError('Logo must be at most 2 MB.')
    try:
        with Image.open(upload) as im:
            if im.format not in ('PNG', 'JPEG', 'WEBP') or im.width * im.height > 4_000_000:
                raise ValueError('Use a PNG, JPEG or WebP logo with at most 4 million pixels.')
            im.load()
            im.thumbnail((512,512))
            output = BytesIO()
            im.convert('RGBA').save(output, format='PNG')
            return output.getvalue()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise ValueError('Logo is not a valid supported image.')


def save_profile(request, pk=None):
    data = read_fields(request)
    if data is None:
        return error('Invalid profile data.')
    fields = {}
    for key, limit in [('name',120),('industry',80),('location',100),('description',2000),('services',2000),('website',200)]:
        value = data.get(key, '')
        if not isinstance(value,str) or len(value.strip()) > limit or (key not in ('services','website') and not value.strip()):
            return error(f'Enter {key} (maximum {limit} characters).')
        fields[key] = value.strip()
    if fields['website']:
        try: URLValidator(schemes=['http','https'])(fields['website'])
        except ValidationError: return error('Website must be a valid http or https URL.')
    names = data.get('technologies', [])
    if not isinstance(names,list) or not 1 <= len(names) <= 20 or any(not isinstance(n,str) or len(n)>80 for n in names):
        return error('Select one or more existing technologies.')
    technologies = list(Technology.objects.filter(name__in=names))
    if len(technologies) != len(set(names)):
        return error('Select existing technologies only.')
    try:
        logo = request.FILES.get('logo')
        if logo:
            fields.update(logo_data=logo_bytes(logo), logo_name='logo.png')
        elif data.get('remove_logo') in ('1', True):
            fields.update(logo_data=None, logo_name='')
        pdf = request.FILES.get('portfolio')
        if pdf:
            if pdf.size > 5 * 1024 * 1024 or not pdf.name.lower().endswith('.pdf'):
                raise ValueError('Portfolio must be a PDF up to 5 MB.')
            content = pdf.read()
            if not content.startswith(b'%PDF-'):
                raise ValueError('Portfolio is not a PDF file.')
            fields.update(portfolio_data=content, portfolio_name=PurePath(pdf.name).name[:120])
        elif data.get('remove_portfolio') in ('1', True):
            fields.update(portfolio_data=None, portfolio_name='')
    except ValueError as exc:
        return error(str(exc))
    try:
        with transaction.atomic():
            if pk is None:
                company = Startup.objects.create(**fields, owner=request.account_user, is_verified=False)
            else:
                company = Startup.objects.select_for_update().filter(pk=pk,owner=request.account_user).defer('logo_data','portfolio_data').first()
                if company is None: return error('Startup not found.',404)
                for k,v in fields.items(): setattr(company,k,v)
                company.is_verified = False
                company.save(update_fields=[*fields,'is_verified'])
            company.technologies.set(technologies)
    except IntegrityError:
        return error('Startup name is already taken.')
    return JsonResponse({'message':'Profile submitted for administrator approval.' if pk is None else 'Profile updated. It requires administrator approval again.', 'startup':{**serialize(company),'is_verified':False}},status=201 if pk is None else 200)


@require_POST
@protected('owner')
def owner_detail(request, pk):
    return save_profile(request, pk)


@require_POST
@protected('owner')
def owner_delete(request, pk):
    count,_ = Startup.objects.filter(pk=pk,owner=request.account_user).delete()
    if not count: return error('Startup not found.',404)
    return JsonResponse({'message':'Startup profile deleted.'})


@require_GET
def asset(request, pk, asset):
    if asset not in ('logo','portfolio'): raise Http404
    company = Startup.objects.filter(pk=pk).defer('logo_data','portfolio_data').first()
    if company is None: raise Http404
    if not company.is_verified:
        grant = current_grant(request)
        if not grant or (grant.user_id != company.owner_id and role(grant.user) != 'admin'):
            raise Http404
    if asset == 'logo' and company.logo_name and company.logo_data:
        response = HttpResponse(bytes(company.logo_data), content_type='image/png')
    elif asset == 'portfolio' and company.portfolio_name and company.portfolio_data:
        response = FileResponse(BytesIO(bytes(company.portfolio_data)), as_attachment=True, filename='startup-portfolio.pdf', content_type='application/pdf')
    else: raise Http404
    response['Cache-Control'] = 'no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
