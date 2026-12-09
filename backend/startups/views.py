import re
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import Startup
from .catalog import catalog


def serialize(company):
    return {'id': company.id, 'name': company.name, 'industry': company.industry,
            'location': company.location, 'description': company.description,
            'website': company.website, 'services': company.services,
            'logo_url': f'/api/startups/{company.pk}/logo/' if company.logo_name else '',
            'portfolio_url': f'/api/startups/{company.pk}/portfolio/' if company.portfolio_name else '',
            'portfolio_name': company.portfolio_name, 'technologies': [t.name for t in company.technologies.all()],
            'technology_details': [{'name': t.name, 'category': t.category} for t in company.technologies.all()]}


def visible():
    return Startup.objects.filter(is_verified=True).defer('logo_data','portfolio_data').prefetch_related('technologies').order_by('name')

@require_GET
def health(request):
    return JsonResponse({'status': 'ok', 'service': 'StartIQ Django'})

@require_GET
def startup_list(request):
    qs = visible()
    for term in request.GET.get('q', '')[:200].split()[:12]:
        qs = qs.filter(Q(name__icontains=term) | Q(industry__icontains=term) | Q(location__icontains=term) | Q(description__icontains=term) | Q(services__icontains=term) | Q(technologies__name__icontains=term))
    for key in ['industry', 'location']:
        if request.GET.get(key): qs = qs.filter(**{key+'__iexact':request.GET[key][:100]})
    names = list(dict.fromkeys(request.GET.getlist('technology') + request.GET.getlist('stack')))
    names = [n for n in names if n]
    if len(names) > 20 or any(len(n) > 80 for n in names):
        return JsonResponse({'error': 'Select at most 20 valid technologies.'}, status=400)
    for name in names:
        qs = qs.filter(technologies__name__iexact=name)
    if request.GET.get('category'):
        qs = qs.filter(technologies__category__iexact=request.GET['category'][:40])
    rows = [serialize(c) for c in qs.distinct()[:100]]
    all_companies = list(visible())
    return JsonResponse({'results': rows, 'catalog': catalog(), 'filters': {'industries': sorted({c.industry for c in all_companies}), 'locations': sorted({c.location for c in all_companies}), 'technologies': sorted({t.name for c in all_companies for t in c.technologies.all()})}})

@require_GET
def recommend(request):
    query = request.GET.get('q', '')[:500].strip().lower()
    if not query: return JsonResponse({'error': 'Enter project requirements.'}, status=400)
    matches = []
    for c in visible():
        fields = [c.industry, c.location, *[t.name for t in c.technologies.all()]]
        found = [f for f in fields if re.search(r'(?<!\w)' + re.escape(f.lower()) + r'(?!\w)', query)]
        if found:
            matches.append({**serialize(c), 'score': len(found), 'reason': 'Matches: ' + ', '.join(found)})
    matches.sort(key=lambda item: (-item['score'], item['name']))
    return JsonResponse({'mode': 'keyword_matching_not_generative_ai', 'results': matches[:5]})
