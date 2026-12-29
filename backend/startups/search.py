"""Shared search for the public directory. The input queryset is approved-only."""
import re

from django.db import connection
from django.db.models import Case, Count, Exists, IntegerField, OuterRef, Q, Value, When
from django.db.models.functions import Lower

from .models import Technology
from .search_index import ranked_ids


def terms(text):
    # Keep punctuated names (C++, C#, Node.js) intact. Support "Python + AWS".
    words = [word for word in re.split(r'[\s,;]+', text.strip()) if word not in ('', '+', '&')]
    return list({word.casefold(): word for word in words}.values())


def has_technology(**filters):
    return Exists(Technology.objects.filter(startups=OuterRef('pk'), **filters))


def term_rank(word):
    """Count only the strongest field for each keyword, independently of stack length."""
    return Case(
        When(name__iexact=word, then=100),
        When(has_technology(name__iexact=word), then=80),
        When(name__icontains=word, then=65),
        When(industry__iexact=word, then=60),
        When(location__iexact=word, then=55),
        When(has_technology(name__icontains=word), then=45),
        When(Q(industry__icontains=word) | Q(location__icontains=word), then=40),
        When(services__icontains=word, then=30),
        When(description__icontains=word, then=10),
        default=0, output_field=IntegerField(),
    )


def search_directory(qs, options):
    words = terms(options.get('q', ''))
    sort = options.get('sort', 'relevance')
    for key in ('industry', 'location'):
        if options.get(key):
            qs = qs.filter(**{key + '__iexact': options[key]})
    if options.get('category'):
        qs = qs.filter(has_technology(category__iexact=options['category']))
    stack = options.get('stack', [])
    if stack and options.get('match') == 'any':
        choices = Q()
        for name in stack:
            choices |= Q(has_technology(name__iexact=name))
        qs = qs.filter(choices)
    else:
        for name in stack:
            qs = qs.filter(has_technology(name__iexact=name))
    for word in terms(options.get('service', '')):
        # Older demo profiles only describe their services in the description.
        qs = qs.filter(Q(services__icontains=word) |
                       Q(services='', description__icontains=word))
    for word in words:
        qs = qs.filter(
            Q(name__icontains=word) | Q(industry__icontains=word) |
            Q(location__icontains=word) | Q(description__icontains=word) |
            Q(services__icontains=word) | has_technology(name__icontains=word)
        )

    order = []
    if sort == 'tech':
        qs = qs.annotate(stack_size=Count('technologies', distinct=True))
        order.append('-stack_size')
    elif sort == 'relevance' and words:
        score = sum((term_rank(w) for w in words), Value(0))
        phrase = ' '.join(words)
        if len(words) > 1:
            score += Case(When(name__iexact=phrase, then=150),
                          When(name__icontains=phrase, then=35), default=0)
        qs = qs.alias(keyword_score=score)
        order.append('-keyword_score')
        if connection.vendor == 'postgresql':
            from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
            vector = (SearchVector('name', weight='A', config='simple')
                      + SearchVector('industry', 'location', weight='B', config='simple')
                      + SearchVector('services', weight='C', config='simple')
                      + SearchVector('description', weight='D', config='simple'))
            qs = qs.alias(full_text_rank=SearchRank(vector, SearchQuery(phrase, config='simple')))
            order.append('-full_text_rank')
        # Optional, bounded tie-breaker. An external hit cannot add or hide a row.
        ids = ranked_ids(phrase)
        if ids:
            qs = qs.alias(index_position=Case(
                *(When(pk=pk, then=i) for i, pk in enumerate(ids)), default=len(ids)))
            order.append('index_position')
    order.extend([Lower('name').desc() if sort == 'za' else Lower('name').asc(), 'pk'])
    return qs.order_by(*order)
