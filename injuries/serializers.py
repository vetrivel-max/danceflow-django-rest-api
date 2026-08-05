import re
from rest_framework import serializers
from .models import Injury


def sanitize_text(value):
    if not value:
        return value
    value = re.sub(r'<[^>]+>', '', str(value))
    value = re.sub(r'[<>"\';{}]', '', value)
    return value.strip()


class InjurySerializer(serializers.ModelSerializer):
    class Meta:
        model = Injury
        fields = ['id', 'user', 'description', 'severity',
                  'date_reported', 'recovery_date', 'notes']

    def validate_description(self, value):
        return sanitize_text(value)

    def validate_notes(self, value):
        return sanitize_text(value)

    def validate_severity(self, value):
        return sanitize_text(value)