from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),          # back to api/ so login = /api/login/
    path('api/attendance/', include('attendance.urls')),
    path('api/injuries/', include('injuries.urls')),
    path('api/performances/', include('performances.urls')),
    path('api/training/', include('training.urls')),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]