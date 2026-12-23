from django.conf import settings
from django.db import models

class LoginGrant(models.Model):
    jti = models.UUIDField(primary_key=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    expires_at = models.DateTimeField(db_index=True)


class GoogleIdentity(models.Model):
    """Google's stable subject identifies an account, not the email address."""
    subject = models.CharField(max_length=255, unique=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
