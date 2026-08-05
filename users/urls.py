from django.urls import path
from .views import (
    LoginView,
    RegisterView,
    UserListView,
    UserDetailView,
    AuditLogView,
    LogoutView,
    ChangePasswordView,
    ClearAuditLogView,
    AdminCreateUserView,
    VerifyOTPView,
    ForgotPasswordView,   # ✅ add this
    ResetPasswordView,    # ✅ add this
)

urlpatterns = [
    path('login/',              LoginView.as_view(),           name='login'),
    path('verify-otp/',         VerifyOTPView.as_view(),        name='verify-otp'),
    path('register/',           RegisterView.as_view(),         name='register'),
    path('users/',              UserListView.as_view(),         name='user-list'),
    path('users/<int:pk>/',     UserDetailView.as_view(),       name='user-detail'),
    path('audit-logs/',         AuditLogView.as_view(),         name='audit-logs'),
    path('logout/',             LogoutView.as_view(),           name='logout'),
    path('change-password/',    ChangePasswordView.as_view(),   name='change-password'),
    path('clear-audit-log/',    ClearAuditLogView.as_view(),    name='clear-audit-log'),
    path('admin-create-user/',  AdminCreateUserView.as_view(),  name='admin-create-user'),
    path('forgot-password/',    ForgotPasswordView.as_view(),   name='forgot-password'),  # ✅
    path('reset-password/',     ResetPasswordView.as_view(),    name='reset-password'),   # ✅
]