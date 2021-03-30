from django.urls import path

from . import views

app_name = "onboarding"

urlpatterns = [
    path("", views.HomeView.as_view()),
]
