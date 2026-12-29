from rest_framework import generics, serializers

from .models import SearchHistory


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchHistory
        fields = ["query", "created_at"]


class HistoryView(generics.ListAPIView):
    serializer_class = HistorySerializer

    def get_queryset(self):
        return SearchHistory.objects.filter(user=self.request.user)  # sirf apni history
