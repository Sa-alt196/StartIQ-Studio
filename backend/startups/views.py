from module4_api.serializers import SearchParams
from .search import search_directory
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import Startup
from .catalog import catalog


def serialize(company):
    return {'id': company.id, 'name': company.name, 'industry': company.industry,
            'location': company.location, 'description': company.description,
            'website': company.website, 'can_inquire': bool(company.owner_id), 'services': company.services,
            'logo_url': f'/api/startups/{company.pk}/logo/' if company.logo_name else '',
            'portfolio_url': f'/api/startups/{company.pk}/portfolio/' if company.portfolio_name else '',
            'portfolio_name': company.portfolio_name, 'technologies': [t.name for t in company.technologies.all()],
            'technology_details': [{'name': t.name, 'category': t.category} for t in company.technologies.all()]}


def visible():
    return Startup.objects.filter(is_verified=True).defer('logo_data','portfolio_data').prefetch_related('technologies').order_by('name')

@require_GET
def health(request):
    return JsonResponse({'status': 'ok', 'service': 'StartIQ Django'})

def directory(options):
    public = visible()
    matches = search_directory(public, options)
    size, page = options['page_size'], options['page']
    start = (page - 1) * size
    data = [serialize(row) for row in matches[start:start + size]]
    items = catalog()
    filters = {
        'industries': sorted(public.order_by().values_list('industry', flat=True).distinct()),
        'locations': sorted(public.order_by().values_list('location', flat=True).distinct()),
        'technologies': sorted(item['name'] for item in items if item['usage']),
    }
    return {'results': data, 'count': matches.count(), 'page': page,
            'page_size': size, 'catalog': items, 'filters': filters}


@require_GET
def startup_list(request):
    params = SearchParams.from_query(request.GET)
    if not params.is_valid():
        return JsonResponse({'error': 'Invalid search filters.', 'fields': params.errors}, status=400)
    return JsonResponse(directory(params.validated_data))

@require_GET
def recommend(request):
    query = request.GET.get('q', '')[:500].strip().lower()
    if not query: return JsonResponse({'error': 'Enter project requirements.'}, status=400)
    from apps.recommendations.services import recommend as find_matches
    matches = find_matches(query)
    return JsonResponse({'mode': 'keyword_matching_not_generative_ai', 'results': matches[:5]})
