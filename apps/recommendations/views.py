from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Recommendation
from .services import recommend


class RequirementInput(serializers.Serializer):
    requirement = serializers.CharField(max_length=500)


class RecommendView(APIView):
    def post(self, request):
        data = RequirementInput(data=request.data)
        data.is_valid(raise_exception=True)
        text = data.validated_data["requirement"]
        result = recommend(text)
        Recommendation.objects.create(user=request.user, requirement=text, result=result)
        return Response({"results": result})
