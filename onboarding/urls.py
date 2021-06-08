from django.urls import path

from . import views

app_name = "onboarding"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("osobni-udaje/", views.PersonalDetailsView.as_view(), name="personal_details"),
    path("kontakty/", views.ContactsView.as_view(), name="contacts"),
    path("profily/", views.ProfilesView.as_view(), name="profiles"),
    path("zadosti/", views.ApplicationsView.as_view(), name="applications"),
]
