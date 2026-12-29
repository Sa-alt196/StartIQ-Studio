from django.conf import settings
from django.db import models


class Recommendation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    requirement = models.TextField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
