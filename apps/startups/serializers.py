from rest_framework import serializers

from .models import Industry, Service, Startup


class IndustrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Industry
        fields = ["id", "name"]


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name"]


class StartupSerializer(serializers.ModelSerializer):
    industry_name = serializers.CharField(source="industry.name", read_only=True)
    technology_names = serializers.StringRelatedField(source="technologies", many=True, read_only=True)

    class Meta:
        model = Startup
        fields = ["id", "name", "slug", "description", "industry", "industry_name", "city",
                  "website", "services", "technologies", "technology_names", "status"]
        read_only_fields = ["status"]  # owner khud approve nahi kar sakta
