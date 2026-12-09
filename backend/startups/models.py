from django.db import models
from django.conf import settings

class Technology(models.Model):
    name = models.CharField(max_length=80, unique=True)
    category = models.CharField(max_length=40)
    def __str__(self): return self.name

class Startup(models.Model):
    name = models.CharField(max_length=120, unique=True)
    industry = models.CharField(max_length=80)
    location = models.CharField(max_length=100)
    description = models.TextField()
    website = models.URLField(blank=True)
    services = models.TextField(blank=True)
    logo_data = models.BinaryField(null=True, editable=False)
    logo_name = models.CharField(max_length=120, blank=True, editable=False)
    portfolio_data = models.BinaryField(null=True, editable=False)
    portfolio_name = models.CharField(max_length=120, blank=True, editable=False)
    technologies = models.ManyToManyField(Technology, related_name='startups')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='owned_startups')
    is_verified = models.BooleanField(default=False)
    def __str__(self): return self.name
