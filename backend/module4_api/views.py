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
    @extend_schema(operation_id="startups_list", parameters=[
        OpenApiParameter('q', OpenApiTypes.STR, description='Up to 12 keywords, 200 characters. All keywords must match.'),
        OpenApiParameter('industry', OpenApiTypes.STR), OpenApiParameter('location', OpenApiTypes.STR),
        OpenApiParameter('category', OpenApiTypes.STR),
        OpenApiParameter('service', OpenApiTypes.STR, description='All service terms, up to 120 characters. Uses description if services are blank.'),
        OpenApiParameter('sort', OpenApiTypes.STR, enum=['relevance', 'az', 'za', 'tech']),
        OpenApiParameter('page', OpenApiTypes.INT, description='Starting at 1.'),
        OpenApiParameter('page_size', OpenApiTypes.INT, description='1 to 100, default 100.'),
        OpenApiParameter('technology', OpenApiTypes.STR, many=True),
        OpenApiParameter('stack', OpenApiTypes.STR, many=True),
    ], responses={200: Directory, 400: OpenApiTypes.OBJECT}, description='Only approved startups. Multiple technology filters use AND. Up to 100 results per page.')
    def get(self, request):
        params = SearchParams.from_query(request.query_params)
        params.is_valid(raise_exception=True)
        return Response(legacy.directory(params.validated_data))


class StartupDetail(PublicRead):
    @extend_schema(responses={200: StartupEntry, 404: OpenApiTypes.OBJECT})
    def get(self, request, pk):
        return Response(legacy.serialize(get_object_or_404(legacy.visible(), pk=pk)))

class TechnologyList(PublicRead):
    @extend_schema(responses=CatalogResponse)
    def get(self, request):
        return Response({'results': catalog()})
