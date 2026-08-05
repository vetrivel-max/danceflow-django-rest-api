import re
from rest_framework import serializers
from .models import TrainingSession


def sanitize_text(value):
    if not value:
        return value
    value = re.sub(r'<[^>]+>', '', str(value))
    value = re.sub(r'[<>"\';{}]', '', value)
    return value.strip()


class TrainingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingSession
        fields = ['id', 'title', 'date', 'time', 'location',
                  'description', 'trainer', 'participants']

    def validate_title(self, value):
        return sanitize_text(value)

    def validate_location(self, value):
        return sanitize_text(value)

    def validate_description(self, value):
        return sanitize_text(value)

    def validate_trainer(self, value):
        return sanitize_text(value)