from django.urls import include, path

from . import views

app_name = "onboarding"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("osobni-udaje/", views.PersonalDetailsView.as_view(), name="personal_details"),
    path("kontakty/", views.ContactsView.as_view(), name="contacts"),
    path(
        "kontakty/potvrdit-email/<str:token>/",
        views.EmailChangeRequestConfirmView.as_view(),
        name="email_change_request_confirm",
    ),
    path(
        "kontakty/nove-potvrzeni-emailu/<int:pk>/",
        views.EmailChangeRequestResendView.as_view(),
        name="email_change_request_resend",
    ),
    path("profily/", views.ProfilesView.as_view(), name="profiles"),
    path(
        "profily/<str:kind>/novy/",
        views.ProfileCreateView.as_view(),
        name="profile_create",
    ),
    path(
        "profily/<str:kind>/", views.ProfileUpdateView.as_view(), name="profile_update"
    ),
    path(
        "profily/<str:kind>/smazat/",
        views.ProfileDeleteView.as_view(),
        name="profile_delete",
    ),
    path(
        "profily/<str:kind>/to/<str:new_kind>/",
        views.ProfileTransferView.as_view(),
        name="profile_transfer",
    ),
    path("zadosti/", views.ApplicationsView.as_view(), name="applications"),
    path(
        "zadosti/prihlaska/",
        views.MembershipApplicationView.as_view(),
        name="membership_application",
    ),
    path(
        "zadosti/prihlaska.pdf",
        views.MembershipApplicationPdfView.as_view(),
        name="membership_application_pdf",
    ),
    path("clenstvi/", views.MembershipView.as_view(), name="membership"),
    path("systemy/", views.SystemsView.as_view(), name="systems"),
    path("markdownx/", include("markdownx.urls")),
]
