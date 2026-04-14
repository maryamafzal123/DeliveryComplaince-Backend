from django.db import models
from .base import BaseModel


class GroupType(BaseModel):
    name = models.CharField(max_length=255, db_index=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return self.name
