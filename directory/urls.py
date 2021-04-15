from django.urls import path

from . import views

app_name = "directory"

urlpatterns = [
    path("", views.HomeView.as_view()),
    path("regiony/", views.AreaIndexView.as_view(), name="area_index"),
    path("regiony/<int:pk>/", views.AreaDetailView.as_view(), name="area_detail"),
]
