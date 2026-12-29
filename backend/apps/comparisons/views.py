"""Adapted from MohaniGupta577, apps/comparisons/views.py at 728c566."""
from django.db import transaction
from django.db.models import Prefetch
from rest_framework import serializers
from rest_framework.response import Response
from apps.security import MemberView
from startups.views import serialize, visible
from .models import Comparison


class CompareInput(serializers.Serializer):
    startup_ids = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=2**63-1),
                                        min_length=2, max_length=4)

    def validate_startup_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError('Choose different startups.')
        return ids


class CompareView(MemberView):
    @transaction.atomic
    def post(self, request):
        data = CompareInput(data=request.data)
        data.is_valid(raise_exception=True)
        ids = data.validated_data['startup_ids']
        found = {s.pk: s for s in visible().filter(id__in=ids)}
        if len(ids) != len(found):
            return Response({'detail': 'Choose two to four public startups.'}, status=400)
        comparison = Comparison.objects.create(user=request.user)
        comparison.startups.set(found.values())
        return Response([serialize(found[i]) for i in ids], status=201)

    def get(self, request):
        rows = Comparison.objects.filter(user=request.user).order_by('-pk').prefetch_related(
            Prefetch('startups', queryset=visible(), to_attr='published'))[:20]
        return Response({'results': [
            {'id': r.pk, 'startups': [{'id': s.pk, 'name': s.name} for s in r.published]}
            for r in rows if len(r.published) >= 2
        ]})
