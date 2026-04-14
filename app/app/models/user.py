from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import QuerySet
from .base import BaseModel
from django.utils import timezone 
from cryptography.fernet import Fernet
from django.conf import settings
import base64
import hashlib

def get_fernet():
    key = hashlib.sha256(
        settings.SECRET_KEY.encode()
    ).digest()
    return Fernet(base64.urlsafe_b64encode(key))

class EncryptedCharField(models.Field):  # ← use base Field not TextField
    
    def __init__(self, *args, **kwargs):
        kwargs['max_length'] = 500
        super().__init__(*args, **kwargs)

    def db_type(self, connection):
        return 'text'  # store as text in PostgreSQL

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs.pop('max_length', None)
        return name, path, args, kwargs

    def get_prep_value(self, value):
        if value is None or value == '':
            return value
        # if value is bytes, decode to str first
        if isinstance(value, bytes):
            value = value.decode()
        try:
            # check if already encrypted
            get_fernet().decrypt(value.encode())
            return value
        except Exception:
            return get_fernet().encrypt(value.encode()).decode()

    def from_db_value(self, value, expression, connection):
        if value is None or value == '':
            return value
        try:
            if isinstance(value, bytes):
                value = value.decode()
            return get_fernet().decrypt(value.encode()).decode()
        except Exception:
            return value

    def to_python(self, value):
        if value is None or value == '':
            return value
        try:
            if isinstance(value, bytes):
                value = value.decode()
            return get_fernet().decrypt(value.encode()).decode()
        except Exception:
            return value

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
    email_verified_at = models.DateTimeField(default=timezone.now)
    
    traccar_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    traccar_username = models.CharField(max_length=255, null=True, blank=True)
    traccar_password = EncryptedCharField(null=True, blank=True)    
    
    vehicles = models.ManyToManyField('Vehicle', related_name='users', blank=True)
    group_types = models.ManyToManyField('GroupType', related_name='users', blank=True)
    units = models.ManyToManyField('Unit', related_name='users', blank=True)

    objects = UserManager()
    all_objects = models.Manager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        base_manager_name = 'all_objects' 
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['deleted_at']),
        ]

    def __str__(self):
        return self.email