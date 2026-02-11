from django.contrib.auth.models import AbstractUser
from django.db import models
from .base import BaseModel


class User(AbstractUser, BaseModel):
    name = models.CharField(max_length=255)

    email = models.EmailField(unique=True, null=True, blank=True)
    username = models.CharField(max_length=150, unique=True)

    email_verified_at = models.DateTimeField(null=True, blank=True)

    traccar_id = models.CharField(max_length=255, null=True, blank=True)
    traccar_username = models.CharField(max_length=255, null=True, blank=True)
    traccar_password = models.CharField(max_length=255, null=True, blank=True)
    
    vehicles = models.ManyToManyField('Vehicle', related_name='users', blank=True)
    group_types = models.ManyToManyField('GroupType', related_name='users', blank=True)
    units = models.ManyToManyField('Unit', related_name='users', blank=True)

    remember_token = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['username']),
            models.Index(fields=['email']),
        ]
