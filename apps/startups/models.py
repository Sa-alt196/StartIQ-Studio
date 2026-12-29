from django.conf import settings
from django.db import models
from django.utils.crypto import get_random_string
from django.utils.text import slugify


class Named(models.Model):  # common name field
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name


class Industry(Named):
    pass


class Service(Named):
    pass


class Startup(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"
        REJECTED = "rejected"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=150, unique=True, editable=False)
    description = models.TextField()
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT)
    city = models.CharField(max_length=80, db_index=True)
    website = models.URLField(blank=True)
    services = models.ManyToManyField(Service, blank=True)  # Many-to-Many
    technologies = models.ManyToManyField("technologies.Technology", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    remarks = models.TextField(blank=True)  # admin ka verification note
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:  # URL ke liye unique naam
            self.slug = f"{slugify(self.name) or 'startup'}-{get_random_string(6).lower()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
