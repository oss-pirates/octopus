from django.urls import include, path, re_path
from django.views.generic.base import RedirectView

from elections.views import CandidateDeclarationPdfView

from . import views

app_name = "onboarding"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("jdu-do-toho/", views.RegistrationView.as_view(), name="registration"),
    path(
        "jdu-do-toho/<str:token>/",
        views.RegistrationNextView.as_view(),
        name="registration_next",
    ),
    path("osobni-udaje/", views.PersonalDetailsView.as_view(), name="personal_details"),
    path("kontakty/", views.ContactsView.as_view(), name="contacts"),
    path(
        "dovednosti-a-zajmy/",
        views.SkillsAndInterestsView.as_view(),
        name="skills_and_interests",
    ),
    path("souhlasy/", views.ConsentsView.as_view(), name="consents"),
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
    re_path(r"profily/.*", RedirectView.as_view(pattern_name="onboarding:profiles")),
    path("medailonky/", views.ProfilesView.as_view(), name="profiles"),
    path(
        "medailonky/<str:kind>/novy/",
        views.ProfileCreateView.as_view(),
        name="profile_create",
    ),
    path(
        "medailonky/<str:kind>/",
        views.ProfileUpdateView.as_view(),
        name="profile_update",
    ),
    path(
        "medailonky/<str:kind>/smazat/",
        views.ProfileDeleteView.as_view(),
        name="profile_delete",
    ),
    path(
        "medailonky/<str:kind>/to/<str:new_kind>/",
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
        "zadosti/registrace-priznivce/",
        views.SupporterApplicationView.as_view(),
        name="supporter_application",
    ),
    path(
        "zadosti/prihlaska.pdf",
        views.MembershipApplicationPdfView.as_view(),
        name="membership_application_pdf",
    ),
    path("clenstvi/", views.MembershipView.as_view(), name="membership"),
    path("clenstvi/platba.png", views.payment_image_view, name="payment_image"),
    path("priznivec/", views.SupporterView.as_view(), name="supporter"),
    path("systemy/", views.SystemsView.as_view(), name="systems"),
    path("volby/", views.ElectionsView.as_view(), name="elections"),
    path(
        "volby/prohlaseni/<int:id>/",
        CandidateDeclarationPdfView.as_view(),
        name="candidate_declaration_pdf",
    ),
    path("markdownx/", include("markdownx.urls")),
]
