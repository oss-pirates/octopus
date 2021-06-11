from django.urls import path

from . import views

app_name = "directory"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("regiony/", views.AreaIndexView.as_view(), name="area_index"),
    path("regiony/<int:pk>/", views.AreaDetailView.as_view(), name="area_detail"),
    path("osoba/<int:pk>/", views.PersonDetailView.as_view(), name="person_detail"),
    path("profil/<int:pk>/", views.ProfileDetailView.as_view(), name="profile_detail"),
    path("hledani/", views.SearchView.as_view(), name="search"),
    # redirects from old lide app
    path("institution/<int:id>/", views.OldInstitutionRedirectView.as_view()),
    path("person/<int:id>/", views.OldPersonRedirectView.as_view()),
    path("personProfile/<int:id>/", views.OldProfileRedirectView.as_view()),
]
