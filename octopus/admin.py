from functools import partial

from django.conf import settings
from django.contrib.admin import AdminSite
from django.urls import path

from applications.views import (
    MembershipApplicationConfirmView,
    MembershipApplicationProcessView,
    SupporterApplicationProcessView,
    VerificationApplicationProcessView,
)
from payments.views import PaymentPairingView
from people.views import (
    PersonActionsView,
    PersonExtendedAutocomplete,
    ProblemTagAutocomplete,
    SystemTagAutocomplete,
)

from .views import HelpView, LDAPGroupsView, UserGroupsChangeView


def apps_sort(priority_list, app):
    try:
        return (priority_list.index(app["app_label"]), app["app_label"])
    except ValueError:
        return (len(priority_list), app["app_label"])


def models_sort(priority_list, model):
    try:
        return (priority_list.index(model["object_name"]), model["name"])
    except ValueError:
        return (len(priority_list), model["name"])


class OctopusAdminSite(AdminSite):
    site_header = "Chobotnice"
    site_title = "Chobotnice"
    site_url = None
    index_title = "Vítejte v chobotnici"
    final_catch_all_view = False

    def get_app_list(self, request):
        app_list = super().get_app_list(request)
        # jen trochu přehážeme pořadí aplikací a modelů na úvodní stránce adminu
        app_list.sort(key=partial(apps_sort, settings.OCTOPUS_APPS_ORDER))
        for app in app_list:
            if app["app_label"] in settings.OCTOPUS_APP_MODELS_ORDER:
                priority_list = settings.OCTOPUS_APP_MODELS_ORDER[app["app_label"]]
                app["models"].sort(key=partial(models_sort, priority_list))
        return app_list

    def get_urls(self):
        urls = [
            path(
                "user_groups_change/",
                self.admin_view(UserGroupsChangeView.as_view()),
                {"admin_site": self},
                name="user_groups_change",
            ),
            path(
                "help/",
                self.admin_view(HelpView.as_view()),
                {"admin_site": self},
                name="help",
            ),
            path(
                "ldap_groups/",
                self.admin_view(LDAPGroupsView.as_view()),
                {"admin_site": self},
                name="ldap_groups",
            ),
            path(
                "verification_process/<int:id>/",
                self.admin_view(VerificationApplicationProcessView.as_view()),
                {"admin_site": self},
                name="verification_process",
            ),
            path(
                "supporter_application_process/<int:id>/",
                self.admin_view(SupporterApplicationProcessView.as_view()),
                {"admin_site": self},
                name="supporter_application_process",
            ),
            path(
                "membership_application_process/<int:id>/",
                self.admin_view(MembershipApplicationProcessView.as_view()),
                {"admin_site": self},
                name="membership_application_process",
            ),
            path(
                "membership_application_confirm/<int:id>/",
                self.admin_view(MembershipApplicationConfirmView.as_view()),
                {"admin_site": self},
                name="membership_application_confirm",
            ),
            path(
                "person_actions/<int:pk>/",
                self.admin_view(PersonActionsView.as_view()),
                {"admin_site": self},
                name="person_actions",
            ),
            path(
                "payment_pairing/<int:id>/",
                self.admin_view(PaymentPairingView.as_view()),
                {"admin_site": self},
                name="payment_pairing",
            ),
            path(
                "_tags/person_system_tags/",
                SystemTagAutocomplete.as_view(),
                name="person_system_tags",
            ),
            path(
                "_tags/person_problem_tags/",
                ProblemTagAutocomplete.as_view(),
                name="person_problem_tags",
            ),
            path(
                "_autocomplete/person_extended/",
                PersonExtendedAutocomplete.as_view(),
                name="person_extended_autocomplete",
            ),
        ]
        return urls + super().get_urls()
