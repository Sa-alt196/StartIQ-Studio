from django.db.models import Q
from rest_framework import generics, serializers

from apps.startups.models import Startup

from .models import Inquiry


class InquirySerializer(serializers.ModelSerializer):
    startup = serializers.PrimaryKeyRelatedField(queryset=Startup.objects.filter(status="approved"))

    class Meta:
        model = Inquiry
        fields = ["id", "startup", "message", "created_at"]


class InquiryView(generics.ListCreateAPIView):
    serializer_class = InquirySerializer

    def get_queryset(self):  # bheji hui ya apne startup par aayi hui
        u = self.request.user
        return Inquiry.objects.filter(Q(user=u) | Q(startup__owner=u))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
