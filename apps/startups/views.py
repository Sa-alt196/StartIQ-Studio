from django.db.models import Q
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from apps.accounts.permissions import AdminOrReadOnly, IsAdminRole, is_admin
from apps.search.models import SearchHistory

from .filters import filter_startups
from .models import Industry, Service, Startup
from .serializers import IndustrySerializer, ServiceSerializer, StartupSerializer


class IndustryViewSet(viewsets.ModelViewSet):
    queryset = Industry.objects.all()
    serializer_class = IndustrySerializer
    permission_classes = [AdminOrReadOnly]


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [AdminOrReadOnly]


class StartupViewSet(viewsets.ModelViewSet):
    serializer_class = StartupSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = "slug"
    filter_backends = [filters.OrderingFilter]  # ?ordering=name
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        user = self.request.user
        qs = Startup.objects.select_related("industry").prefetch_related("technologies", "services")
        if not is_admin(user):  # public ko sirf approved
            visible = Q(status="approved")
            if user.is_authenticated:
                visible |= Q(owner=user)
            qs = qs.filter(visible)
        if self.action == "list":
            qs = filter_startups(qs, self.request.query_params)
        return qs

    def list(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.query_params:
            SearchHistory.objects.create(user=request.user, query=request.query_params.urlencode()[:500])
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        if self.request.user.role != "owner" and not is_admin(self.request.user):
            raise PermissionDenied("Sirf startup owner register kar sakta hai")
        serializer.save(owner=self.request.user)

    def check_owner(self, startup):
        if startup.owner != self.request.user and not is_admin(self.request.user):
            raise PermissionDenied("Yeh aapka startup nahi hai")

    def perform_update(self, serializer):
        self.check_owner(serializer.instance)
        extra = {} if is_admin(self.request.user) else {"status": "pending"}  # edit ke baad dobara verify
        serializer.save(**extra)

    def perform_destroy(self, instance):
        self.check_owner(instance)
        instance.delete()

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated, IsAdminRole])
    def verify(self, request, slug=None):
        startup = self.get_object()
        status = request.data.get("status")
        if status not in ["approved", "rejected"]:
            return Response({"status": "approved ya rejected bhejo"}, status=400)
        startup.status = status
        startup.remarks = request.data.get("remarks", "")
        startup.verified_by = request.user
        startup.save()
        return Response(self.get_serializer(startup).data)
