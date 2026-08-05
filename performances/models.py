from django.db import models
from users.models import CustomUser

class Performance(models.Model):
    title = models.CharField(max_length=200)
    date = models.DateField()
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    participants = models.ManyToManyField(CustomUser, blank=True)

    def __str__(self):
        return f"{self.title} - {self.date}"