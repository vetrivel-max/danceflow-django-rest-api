from django.urls import path
from .views import InjuryListView

urlpatterns = [
    path('', InjuryListView.as_view()),
]