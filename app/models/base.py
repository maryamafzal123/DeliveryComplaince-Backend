import uuid
from django.db import models
from django.utils import timezone

class ActiveManager(models.Manager):
	def get_queryset(self):
		return super().get_queryset().filter(delete_at__isnull=True)
class BaseModel(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    objects = ActiveManager()
    all_objects=models.Manager()
    
    class Meta:
        abstract = True
        
    def soft_delete(self):
        self.delete_at = timezone.now()
        self.save()

