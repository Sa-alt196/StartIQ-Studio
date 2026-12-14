from rest_framework import serializers

class SearchParams(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    industry = serializers.CharField(max_length=100, required=False, allow_blank=True)
    location = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category = serializers.CharField(max_length=40, required=False, allow_blank=True)
    technology = serializers.ListField(child=serializers.CharField(max_length=80, allow_blank=True), max_length=20, required=False)
    stack = serializers.ListField(child=serializers.CharField(max_length=80, allow_blank=True), max_length=20, required=False)
    def validate(self, attrs):
        if len(set(filter(None, attrs.get('technology', []) + attrs.get('stack', [])))) > 20:
            raise serializers.ValidationError('Select at most 20 technologies.')
        return attrs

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
    results = StartupEntry(many=True)
    catalog = TechnologyEntry(many=True)
    filters = Filters()

class CatalogResponse(serializers.Serializer):
    results = TechnologyEntry(many=True)
