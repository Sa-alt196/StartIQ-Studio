"""Adapted from MohaniGupta577, apps/inquiries/views.py at 728c566."""
from django.db.models import Q
from rest_framework import serializers
from rest_framework.response import Response
from apps.security import MemberView
from startups.models import Startup
from .models import Inquiry


class InquirySerializer(serializers.ModelSerializer):
    startup = serializers.PrimaryKeyRelatedField(
        queryset=Startup.objects.filter(is_verified=True, owner__isnull=False).only('id'),
        pk_field=serializers.IntegerField(min_value=1, max_value=2**63-1))
    name = serializers.CharField(source='startup.name', read_only=True)

    class Meta:
        model = Inquiry
        fields = ['id', 'startup', 'name', 'message', 'created_at']


class InquiryView(MemberView):
    def get(self, request):
        u = request.user
        rows = Inquiry.objects.filter(Q(user=u) | Q(startup__owner=u)).select_related(
            'startup').only('user_id', 'startup__name', 'startup__owner_id', 'message', 'created_at')[:20]
        return Response({'results': [
            {**InquirySerializer(r).data, 'sent': r.user_id == u.pk} for r in rows
        ]})

    def post(self, request):
        serializer = InquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=201)
