from django.urls import path
from .views import PerformanceListView

urlpatterns = [
    path('', PerformanceListView.as_view()),
]