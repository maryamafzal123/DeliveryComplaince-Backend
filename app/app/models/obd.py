from django.db import models
from django.conf import settings
from .base import BaseModel

class Obd(BaseModel):
  name=models.CharField(max_length=255)
  description=models.TextField(null=True,blank=True)
  unit=models.CharField(max_length=255)
  io=models.CharField(max_length=255)
  yaxis=models.CharField(max_length=255)
  
  def __str__(self):
        return self.name
  
  
  