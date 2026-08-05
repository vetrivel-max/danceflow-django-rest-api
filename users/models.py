from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('director', 'Director'),
        ('coach', 'Coach'),
        ('artist', 'Artist'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    age = models.IntegerField(null=True, blank=True)

    # ✅ New fields for Gmail OTP
    email = models.EmailField(unique=True, blank=True, default='')
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(blank=True, null=True)
    def __str__(self):
        return self.username


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('failed_login', 'Failed Login'),
        ('register', 'Register'),
        ('delete_user', 'Delete User'),
        ('change_role', 'Change Role'),
        ('view_users', 'View Users'),
        ('change_password', 'Change Password'),
        ('otp_sent', 'OTP Sent'),
        ('otp_failed', 'OTP Failed'),
        ('otp_verified', 'OTP Verified'),
    ]

    user = models.CharField(max_length=150)
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    details = models.TextField(blank=True, null=True)
    ip_address = models.CharField(max_length=50, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"

    class Meta:
        ordering = ['-timestamp']