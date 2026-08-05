import re
from rest_framework import serializers
from .models import Attendance


def sanitize_text(value):
    if not value:
        return value
    value = re.sub(r'<[^>]+>', '', str(value))
    value = re.sub(r'[<>"\';{}]', '', value)
    return value.strip()


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ['id', 'user', 'date', 'status', 'notes', 'created_at']

    def validate_notes(self, value):
        return sanitize_text(value)

    def validate_status(self, value):
        return sanitize_text(value)