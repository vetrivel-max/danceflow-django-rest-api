from django.db import models
from users.models import CustomUser

class TrainingSession(models.Model):
    title = models.CharField(max_length=200)
    date = models.DateField()
    time = models.TimeField()
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    trainer = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='training_sessions')
    participants = models.ManyToManyField(CustomUser, blank=True, related_name='trainings')

    def __str__(self):
        return f"{self.title} - {self.date}"