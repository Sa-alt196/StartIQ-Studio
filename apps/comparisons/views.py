from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.startups.models import Startup
from apps.startups.serializers import StartupSerializer

from .models import Comparison


class CompareInput(serializers.Serializer):
    startup_ids = serializers.ListField(child=serializers.IntegerField(), min_length=2, max_length=4)


class CompareView(APIView):
    def post(self, request):
        data = CompareInput(data=request.data)
        data.is_valid(raise_exception=True)
        ids = set(data.validated_data["startup_ids"])
        found = Startup.objects.filter(id__in=ids, status="approved")
        if len(ids) < 2 or found.count() != len(ids):
            return Response({"detail": "2 se 4 alag approved startups chuno"}, status=400)
        Comparison.objects.create(user=request.user).startups.set(found)
        return Response(StartupSerializer(found, many=True).data, status=201)
