import re
from rest_framework import serializers
from .models import Performance


def sanitize_text(value):
    if not value:
        return value
    value = re.sub(r'<[^>]+>', '', str(value))
    value = re.sub(r'[<>"\';{}]', '', value)
    return value.strip()


class PerformanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Performance
        fields = ['id', 'title', 'date', 'location',
                  'description', 'participants']

    def validate_title(self, value):
        return sanitize_text(value)

    def validate_location(self, value):
        return sanitize_text(value)

    def validate_description(self, value):
        return sanitize_text(value)