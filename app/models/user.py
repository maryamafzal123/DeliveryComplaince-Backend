from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import QuerySet
from .base import BaseModel
from django_cryptography.fields import encrypt

class UserManager(BaseUserManager):

    def get_queryset(self) -> QuerySet:
        return super().get_queryset().filter(deleted_at__isnull=True)  

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)

class User(AbstractUser, BaseModel):
    username = None
    first_name = None
    last_name = None

    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(unique=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)

    traccar_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    traccar_username = models.CharField(max_length=255, null=True, blank=True)
    traccar_password = encrypt(models.CharField(max_length=255, null=True, blank=True))
    
    vehicles = models.ManyToManyField('Vehicle', related_name='users', blank=True)
    group_types = models.ManyToManyField('GroupType', related_name='users', blank=True)
    units = models.ManyToManyField('Unit', related_name='users', blank=True)

    objects = UserManager()
    all_objects = BaseUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['deleted_at']),
        ]

    def __str__(self):
        return self.email