from django.db.models import Q


def filter_startups(qs, params):
    """?q= &industry= &city= &service= &tech=Django,React &match=any"""
    if q := params.get("q"):
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if v := params.get("industry"):
        qs = qs.filter(industry__name__iexact=v)
    if v := params.get("city"):
        qs = qs.filter(city__iexact=v)
    if v := params.get("service"):
        qs = qs.filter(services__name__iexact=v)
    names = [t.strip() for t in params.get("tech", "").split(",") if t.strip()]
    if names and params.get("match") == "any":  # koi ek technology
        query = Q()
        for n in names:
            query |= Q(technologies__name__iexact=n)
        qs = qs.filter(query)
    else:  # saari technologies zaruri
        for n in names:
            qs = qs.filter(technologies__name__iexact=n)
    return qs.distinct()
