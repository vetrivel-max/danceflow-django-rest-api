import re
import random
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.core.cache import cache
from .models import CustomUser, AuditLog
from .serializers import UserSerializer


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


def log_action(user, action, details='', ip=''):
    AuditLog.objects.create(
        user=user if isinstance(user, str) else (user.username if user else 'system'),
        action=action,
        details=details,
        ip_address=ip
    )


def sanitize_input(value):
    if not value:
        return value
    value = re.sub(r'<[^>]+>', '', str(value))
    value = re.sub(r'[<>"\';{}]', '', value)
    return value.strip()


def send_otp_email(user, otp):
    """Send OTP email to user."""
    send_mail(
        subject='DanceFlow — Your Login OTP',
        message=f'''
Hello {user.username},

Your DanceFlow verification code is:

        {otp}

This OTP expires in 5 minutes.
Do not share this code with anyone.

If you did not request this, please ignore this email.

— DanceFlow Security Team
        ''',
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False,
    )


class LoginView(APIView):
    """
    Step 1 of 2FA login.
    Verifies username + password, then sends OTP to Gmail.
    """
    def post(self, request):
        username = sanitize_input(request.data.get('username', ''))
        password = request.data.get('password', '')
        ip = get_client_ip(request)

        if not username or not password:
            return Response({
                'error': 'Username and password are required'
            }, status=400)

        cache_key = f'login_attempts_{username}'
        attempts = cache.get(cache_key, 0)

        if attempts >= 5:
            log_action(None, 'failed_login',
                      f'Account locked for {username} - too many attempts', ip)
            return Response({
                'error': 'Too many login attempts. Please wait 15 minutes.'
            }, status=429)

        user = authenticate(username=username, password=password)

        if not user:
            cache.set(cache_key, attempts + 1, 900)
            log_action(None, 'failed_login',
                      f'Failed attempt {attempts + 1} for {username}', ip)
            return Response({'error': 'Invalid credentials'}, status=401)

        if not user.email:
            return Response({
                'error': 'No email linked to this account. Contact admin.'
            }, status=400)

        # Generate 4-digit OTP
        otp = str(random.randint(1000, 9999))
        user.otp = otp
        user.otp_created_at = timezone.now()
        user.save()

        # Send OTP to Gmail
        try:
            send_otp_email(user, otp)
        except Exception as e:
            return Response({
                'error': f'Failed to send OTP: {str(e)}'
            }, status=500)

        cache.delete(cache_key)
        log_action(user, 'otp_sent', f'OTP sent to {user.email}', ip)

        # Mask email for privacy — show only first 3 chars
        masked = user.email[:3] + '***@' + user.email.split('@')[1]

        return Response({
            'message': f'OTP sent to {masked}',
            'email_hint': masked,
            'requires_otp': True
        })


class VerifyOTPView(APIView):
    """
    Step 2 of 2FA login.
    Verifies OTP and issues JWT token.
    """
    def post(self, request):
        username = sanitize_input(request.data.get('username', ''))
        otp_input = request.data.get('otp', '').strip()
        ip = get_client_ip(request)

        if not username or not otp_input:
            return Response({
                'error': 'Username and OTP are required'
            }, status=400)

        try:
            user = CustomUser.objects.get(username=username)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

        if not user.otp or not user.otp_created_at:
            return Response({
                'error': 'No OTP found. Please login again.'
            }, status=400)

        # Check OTP expiry — 5 minutes
        otp_age = timezone.now() - user.otp_created_at
        if otp_age.total_seconds() > 300:
            user.otp = None
            user.otp_created_at = None
            user.save()
            return Response({
                'error': 'OTP has expired. Please login again.'
            }, status=400)

        # Check OTP matches
        if user.otp != otp_input:
            log_action(user, 'otp_failed', 'Wrong OTP entered', ip)
            return Response({
                'error': 'Incorrect OTP. Please try again.'
            }, status=400)

        # OTP correct — clear it and issue JWT
        user.otp = None
        user.otp_created_at = None
        user.save()

        refresh = RefreshToken.for_user(user)
        log_action(user, 'login', '2FA login successful', ip)

        return Response({
            'token': str(refresh.access_token),
            'refresh': str(refresh),
            'role': user.role,
            'username': user.username
        })


class RegisterView(APIView):
    def post(self, request):
        step = request.data.get('step', '1')
        ip   = get_client_ip(request)

        # ── STEP 1: Validate + send OTP ──────────────────────
        if step == '1':
            username = sanitize_input(request.data.get('username', ''))
            email    = request.data.get('email', '').strip().lower()
            password = request.data.get('password', '')

            if not username or not email or not password:
                return Response({'error': 'Username, email and password are required'}, status=400)

            if len(username) < 3:
                return Response({'error': 'Username must be at least 3 characters'}, status=400)

            if '@' not in email or '.' not in email:
                return Response({'error': 'Please enter a valid email address'}, status=400)

            if len(password) < 8:
                return Response({'error': 'Password must be at least 8 characters'}, status=400)

            if not any(c.isupper() for c in password):
                return Response({'error': 'Password must contain at least one uppercase letter'}, status=400)

            if not any(c.isdigit() for c in password):
                return Response({'error': 'Password must contain at least one number'}, status=400)

            if CustomUser.objects.filter(username=username).exists():
                return Response({'error': 'Username already taken'}, status=400)

            if CustomUser.objects.filter(email=email).exists():
                return Response({'error': 'Email already registered'}, status=400)

            # Generate 6-digit OTP
            otp = str(random.randint(100000, 999999))

            # Save to cache for 10 minutes
            cache.set(f'register_{email}', {
                'username': username,
                'email':    email,
                'password': password,
                'otp':      otp
            }, 600)

            # Send OTP email
            try:
                send_mail(
                    subject='DanceFlow — Verify your email',
                    message=f'Hello {username},\n\nYour DanceFlow verification code is:\n\n        {otp}\n\nThis code expires in 10 minutes.\nDo not share this with anyone.\n\n— DanceFlow Team',
                    from_email=None,
                    recipient_list=[email],
                    fail_silently=False,
                )
            except Exception as e:
                return Response({'error': f'Failed to send OTP email: {str(e)}'}, status=500)

            masked = email[:3] + '***@' + email.split('@')[1]
            log_action('system', 'otp_sent', f'Registration OTP sent to {masked}', ip)

            return Response({
                'message': f'OTP sent to {masked}',
                'email_hint': masked,
                'step': '2'
            })

        # ── STEP 2: Verify OTP + create account ──────────────
        elif step == '2':
            email     = request.data.get('email', '').strip().lower()
            otp_input = request.data.get('otp', '').strip()

            if not email or not otp_input:
                return Response({'error': 'Email and OTP are required'}, status=400)

            cached = cache.get(f'register_{email}')

            if not cached:
                return Response({'error': 'OTP expired. Please register again.'}, status=400)

            if cached['otp'] != otp_input:
                return Response({'error': 'Incorrect OTP. Please try again.'}, status=400)

            # OTP correct — create account
            serializer = UserSerializer(data={
                'username': cached['username'],
                'email':    cached['email'],
                'password': cached['password'],
                'role':     'artist'
            })

            if serializer.is_valid():
                user = serializer.save()
                cache.delete(f'register_{email}')
                log_action(user, 'register', f'New artist registered: {user.username}', ip)
                return Response({'message': 'Account created successfully! You can now log in.'}, status=201)

            return Response(serializer.errors, status=400)

        return Response({'error': 'Invalid step'}, status=400)


class AdminCreateUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != 'admin':
            return Response({'error': 'Permission denied — admin only'}, status=403)

        username = sanitize_input(request.data.get('username', ''))
        email    = request.data.get('email', '').strip().lower()
        password = request.data.get('password', '')
        role     = sanitize_input(request.data.get('role', 'artist'))
        ip       = get_client_ip(request)

        if not username or not password or not email:
            return Response({
                'error': 'Username, email and password are required'
            }, status=400)

        if role not in ['artist', 'coach', 'admin', 'director']:
            return Response({'error': 'Invalid role'}, status=400)

        if CustomUser.objects.filter(username=username).exists():
            return Response({'error': 'Username already exists'}, status=400)

        if CustomUser.objects.filter(email=email).exists():
            return Response({'error': 'Email already registered'}, status=400)

        if len(password) < 8:
            return Response({
                'error': 'Password must be at least 8 characters'
            }, status=400)

        serializer = UserSerializer(data={
            'username': username,
            'email': email,
            'password': password,
            'role': role
        })
        if serializer.is_valid():
            user = serializer.save()
            log_action(request.user, 'admin_create_user',
                      f'Admin created {role}: {username}', ip)
            return Response({
                'message': f'{role.capitalize()} account created successfully'
            }, status=201)
        return Response(serializer.errors, status=400)


class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'admin':
            return Response({
                'error': 'You do not have permission to view this'
            }, status=403)
        ip = get_client_ip(request)
        log_action(request.user, 'view_users', 'Admin viewed user list', ip)
        users = CustomUser.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if request.user.role != 'admin':
            return Response({'error': 'Permission denied'}, status=403)
        try:
            ip = get_client_ip(request)
            user = CustomUser.objects.get(pk=pk)
            old_role = user.role
            user.role = request.data.get('role', user.role)
            user.save()
            log_action(request.user, 'change_role',
                      f'Changed {user.username} from {old_role} to {user.role}', ip)
            return Response({'message': 'Role updated successfully'})
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

    def delete(self, request, pk):
        if request.user.role != 'admin':
            return Response({'error': 'Permission denied'}, status=403)
        try:
            ip = get_client_ip(request)
            user = CustomUser.objects.get(pk=pk)
            username = user.username
            user.delete()
            log_action(request.user, 'delete_user',
                      f'Deleted user: {username}', ip)
            return Response({'message': 'User deleted'}, status=204)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)


class AuditLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'admin':
            return Response({'error': 'Permission denied'}, status=403)
        logs = AuditLog.objects.all().order_by('-timestamp')[:50]
        data = [{
            'user': log.user,
            'action': log.action,
            'details': log.details,
            'ip_address': log.ip_address,
            'timestamp': log.timestamp
        } for log in logs]
        return Response(data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            ip = get_client_ip(request)
            refresh_token = request.data.get('refresh')
            if not refresh_token:
                return Response({
                    'error': 'Refresh token required'
                }, status=400)
            token = RefreshToken(refresh_token)
            token.blacklist()
            log_action(request.user, 'logout',
                      'User logged out - token blacklisted', ip)
            return Response({'message': 'Logged out successfully'})
        except TokenError:
            return Response({'error': 'Invalid or expired token'}, status=400)
        except Exception as e:
            return Response({'error': str(e)}, status=400)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password', '')
        new_password = request.data.get('new_password', '')
        ip = get_client_ip(request)

        if not old_password or not new_password:
            return Response({
                'error': 'Both old and new password required'
            }, status=400)

        if not request.user.check_password(old_password):
            return Response({
                'error': 'Old password is incorrect'
            }, status=400)

        if old_password == new_password:
            return Response({
                'error': 'New password must be different from old password'
            }, status=400)

        if len(new_password) < 8:
            return Response({
                'error': 'New password must be at least 8 characters'
            }, status=400)

        if not any(char.isdigit() for char in new_password):
            return Response({
                'error': 'New password must contain at least one number'
            }, status=400)

        if not any(char.isupper() for char in new_password):
            return Response({
                'error': 'New password must contain at least one uppercase letter'
            }, status=400)

        request.user.set_password(new_password)
        request.user.save()
        log_action(request.user, 'change_password',
                  'Password changed successfully', ip)
        return Response({'message': 'Password changed successfully'})


class ClearAuditLogView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        if request.user.role != 'admin':
            return Response({'error': 'Permission denied'}, status=403)
        AuditLog.objects.all().delete()
        log_action(request.user, 'clear_audit_log',
                  'Admin cleared audit log', get_client_ip(request))
        return Response({'message': 'Audit log cleared successfully'})
    # ========== FORGOT PASSWORD ==========
class ForgotPasswordView(APIView):
    """
    Step 1 — User submits their Gmail.
    Backend finds the account and sends OTP.
    """
    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        ip    = get_client_ip(request)

        if not email:
            return Response({'error': 'Email is required'}, status=400)

        # Rate limit — max 3 reset attempts per email per 15 min
        cache_key = f'reset_attempts_{email}'
        attempts  = cache.get(cache_key, 0)
        if attempts >= 3:
            return Response({
                'error': 'Too many reset attempts. Please wait 15 minutes.'
            }, status=429)

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            # Don't reveal whether email exists — security best practice
            return Response({
                'message': 'If this email is registered, an OTP has been sent.'
            })

        # Generate OTP
        otp = str(random.randint(1000, 9999))
        user.otp            = otp
        user.otp_created_at = timezone.now()
        user.save()

        # Send OTP email
        try:
            send_mail(
                subject='DanceFlow — Password Reset OTP',
                message=f'''
Hello {user.username},

You requested a password reset for your DanceFlow account.

Your OTP code is:

        {otp}

This OTP expires in 5 minutes.
If you did not request this, please ignore this email.

— DanceFlow Security Team
                ''',
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False,
            )
        except Exception as e:
            return Response({
                'error': f'Failed to send OTP: {str(e)}'
            }, status=500)

        cache.set(cache_key, attempts + 1, 900)
        log_action(user, 'forgot_password',
                  f'Password reset OTP sent to {email}', ip)

        masked = email[:3] + '***@' + email.split('@')[1]
        return Response({
            'message': f'OTP sent to {masked}',
            'email_hint': masked,
            'requires_otp': True
        })


class ResetPasswordView(APIView):
    """
    Step 2 — User submits OTP + new password.
    Backend verifies OTP and updates password.
    """
    def post(self, request):
        email        = request.data.get('email', '').strip().lower()
        otp_input    = request.data.get('otp', '').strip()
        new_password = request.data.get('new_password', '')
        confirm_pass = request.data.get('confirm_password', '')
        ip           = get_client_ip(request)

        if not all([email, otp_input, new_password, confirm_pass]):
            return Response({'error': 'All fields are required'}, status=400)

        if new_password != confirm_pass:
            return Response({'error': 'Passwords do not match'}, status=400)

        if len(new_password) < 8:
            return Response({
                'error': 'Password must be at least 8 characters'
            }, status=400)

        if not any(c.isdigit() for c in new_password):
            return Response({
                'error': 'Password must contain at least one number'
            }, status=400)

        if not any(c.isupper() for c in new_password):
            return Response({
                'error': 'Password must contain at least one uppercase letter'
            }, status=400)

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

        if not user.otp or not user.otp_created_at:
            return Response({
                'error': 'No OTP found. Please request a new one.'
            }, status=400)

        # Check expiry — 5 minutes
        otp_age = timezone.now() - user.otp_created_at
        if otp_age.total_seconds() > 300:
            user.otp            = None
            user.otp_created_at = None
            user.save()
            return Response({
                'error': 'OTP has expired. Please request a new one.'
            }, status=400)

        if user.otp != otp_input:
            log_action(user, 'otp_failed', 'Wrong OTP on password reset', ip)
            return Response({'error': 'Incorrect OTP'}, status=400)

        # All checks passed — reset password
        user.set_password(new_password)
        user.otp            = None
        user.otp_created_at = None
        user.save()

        log_action(user, 'change_password',
                  'Password reset via forgot password flow', ip)

        return Response({'message': 'Password reset successfully!'})