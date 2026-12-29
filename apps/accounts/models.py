from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """User banane ka logic (username ki jagah email)."""

    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email zaruri hai")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)  # password hash hota hai
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)  # admin panel access
        extra.setdefault("is_superuser", True)  # saari permissions
        extra.setdefault("role", User.Role.ADMIN)
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):  # allowed roles
        USER = "user", "User"
        OWNER = "owner", "Startup Owner"
        ADMIN = "admin", "Admin"

    username = None  # username hata diya
    email = models.EmailField(unique=True)  # same email do baar nahi
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)

    USERNAME_FIELD = "email"  # login email se
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email
