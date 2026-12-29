from rest_framework import serializers
from startups.search import terms

class SearchParams(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    service = serializers.CharField(max_length=120, required=False, allow_blank=True)
    sort = serializers.ChoiceField(choices=('relevance', 'az', 'za', 'tech'), default='relevance')
    page = serializers.IntegerField(min_value=1, max_value=1000000, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=100)
    industry = serializers.CharField(max_length=100, required=False, allow_blank=True)
    location = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category = serializers.CharField(max_length=40, required=False, allow_blank=True)
    technology = serializers.ListField(child=serializers.CharField(max_length=80, allow_blank=True), max_length=20, required=False)
    stack = serializers.ListField(child=serializers.CharField(max_length=80, allow_blank=True), max_length=20, required=False)

    match = serializers.ChoiceField(choices=('all','any'), default='all')

    def validate(self, attrs):
        for key in ('q', 'service'):
            if len(terms(attrs.get(key, ''))) > 12:
                raise serializers.ValidationError({key: 'Enter up to 12 search terms.'})
        names = {t.casefold(): t for t in attrs.pop('technology', []) + attrs.get('stack', []) if t}
        if len(names) > 20:
            raise serializers.ValidationError('Select at most 20 technologies.')
        attrs['stack'] = list(names.values())
        return attrs

    @classmethod
    def from_query(cls, params):
        data = {k: params[k] for k in ('q', 'industry', 'location', 'service',
                                       'category', 'sort', 'page', 'page_size') if k in params}
        data.update({k: params.getlist(k) for k in ('technology', 'stack') if k in params})
        if 'city' in params and not data.get('location'):
            data['location'] = params['city']
        if 'tech' in params:
            data.setdefault('stack', []).extend(
                n.strip() for part in params.getlist('tech') for n in part.split(',') if n.strip())
        if 'match' in params:
            data['match'] = params['match']
        return cls(data=data)

class TechnologyDetail(serializers.Serializer):
    name = serializers.CharField()
    category = serializers.CharField()

class TechnologyEntry(TechnologyDetail):
    id = serializers.IntegerField()
    usage = serializers.IntegerField()

class StartupEntry(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    industry = serializers.CharField()
    location = serializers.CharField()
    description = serializers.CharField()
    website = serializers.CharField(allow_blank=True)
    services = serializers.CharField(allow_blank=True)
    can_inquire = serializers.BooleanField()
    logo_url = serializers.CharField(allow_blank=True)
    portfolio_url = serializers.CharField(allow_blank=True)
    portfolio_name = serializers.CharField(allow_blank=True)
    technologies = serializers.ListField(child=serializers.CharField())
    technology_details = TechnologyDetail(many=True)

class Filters(serializers.Serializer):
    industries = serializers.ListField(child=serializers.CharField())
    locations = serializers.ListField(child=serializers.CharField())
    technologies = serializers.ListField(child=serializers.CharField())

class Directory(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    results = StartupEntry(many=True)
    catalog = TechnologyEntry(many=True)
    filters = Filters()

class CatalogResponse(serializers.Serializer):
    results = TechnologyEntry(many=True)
