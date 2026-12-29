from rest_framework import serializers
from rest_framework.response import Response
from apps.security import MemberView
from .models import Recommendation
from .services import recommend


class RequirementInput(serializers.Serializer):
    requirement = serializers.CharField(max_length=500)


class RecommendView(MemberView):
    def post(self, request):
        data = RequirementInput(data=request.data)
        data.is_valid(raise_exception=True)
        text = data.validated_data['requirement']
        results = recommend(text)
        Recommendation.objects.create(user=request.user, requirement=text,
            result=[{k: item[k] for k in ('id','score','matched')} for item in results])
        return Response({'results': results})

    def get(self, request):
        rows = Recommendation.objects.filter(user=request.user).order_by('-pk')[:20]
        return Response({'results': list(rows.values('id', 'requirement', 'created_at'))})
