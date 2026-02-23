from django.contrib.auth.models import AbstractUser
from django.db import models
from .base import BaseModel
class User(AbstractUser, BaseModel):

    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(unique=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)

    traccar_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    traccar_username = models.CharField(max_length=255, null=True, blank=True)
    traccar_password = models.CharField(max_length=255, null=True, blank=True)

    vehicles = models.ManyToManyField('Vehicle', related_name='users', blank=True)
    group_types = models.ManyToManyField('GroupType', related_name='users', blank=True)
    units = models.ManyToManyField('Unit', related_name='users', blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['deleted_at']),
        ]

    def __str__(self):
        return self.email