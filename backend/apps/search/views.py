"""Personal history based on MohaniGupta577's search app, explicitly saved by users."""
from rest_framework import serializers
from rest_framework.response import Response
from apps.security import MemberView
from .models import SearchHistory


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchHistory
        fields = ['id', 'query', 'created_at']


class HistoryView(MemberView):
    def get(self, request):
        rows = SearchHistory.objects.filter(user=request.user)[:20]
        return Response({'results': HistorySerializer(rows, many=True).data})

    def post(self, request):
        data = HistorySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        data.save(user=request.user)
        return Response(data.data, status=201)
