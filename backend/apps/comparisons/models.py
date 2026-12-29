from django.conf import settings
from django.db import models


class Comparison(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    startups = models.ManyToManyField("startups.Startup")
    created_at = models.DateTimeField(auto_now_add=True)
