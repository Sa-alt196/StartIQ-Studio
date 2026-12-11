import json
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from startups import views as legacy
from startups.catalog import catalog
from .serializers import SearchParams, Directory, StartupEntry, CatalogResponse

class PublicRead(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

class StartupList(PublicRead):
    @extend_schema(parameters=[
        OpenApiParameter('q', OpenApiTypes.STR, description='Keyword, up to 200 characters'),
        OpenApiParameter('industry', OpenApiTypes.STR), OpenApiParameter('location', OpenApiTypes.STR),
        OpenApiParameter('category', OpenApiTypes.STR),
        OpenApiParameter('technology', OpenApiTypes.STR, many=True),
        OpenApiParameter('stack', OpenApiTypes.STR, many=True),
    ], responses={200: Directory, 400: OpenApiTypes.OBJECT}, description='Only approved startups. Multiple technology filters use AND. Up to 100 results, as in the existing API.')
    def get(self, request):
        params = request.query_params
        data = {key: params.get(key) for key in ('q','industry','location','category') if key in params}
        data.update({key: params.getlist(key) for key in ('technology','stack') if key in params})
        validator = SearchParams(data=data)
        validator.is_valid(raise_exception=True)
        # Reuse the existing validated, verified-only Django directory logic.
        result = legacy.startup_list(request._request)
        return Response(json.loads(result.content), status=result.status_code)

class StartupDetail(PublicRead):
    @extend_schema(responses={200: StartupEntry, 404: OpenApiTypes.OBJECT})
    def get(self, request, pk):
        return Response(legacy.serialize(get_object_or_404(legacy.visible(), pk=pk)))

class TechnologyList(PublicRead):
    @extend_schema(responses=CatalogResponse)
    def get(self, request):
        return Response({'results': catalog()})
