from django.urls import path

from . import views

app_name = "onboarding"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("zadosti/", views.ApplicationsView.as_view(), name="applications"),
]
