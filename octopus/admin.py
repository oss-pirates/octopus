from django.contrib.admin import AdminSite
from django.urls import path

from applications.views import (
    MembershipApplicationConfirmView,
    MembershipApplicationProcessView,
    SupporterApplicationProcessView,
    VerificationApplicationProcessView,
)
from people.views import PersonActionsView

from .views import HelpView, LDAPGroupsView, UserGroupsChangeView


class OctopusAdminSite(AdminSite):
    site_header = "Chobotnice"
    site_title = "Chobotnice"
    site_url = None
    index_title = "Vítejte v chobotnici"

    def get_urls(self):
        urls = super().get_urls()
        urls.append(
            path(
                "user_groups_change/",
                self.admin_view(UserGroupsChangeView.as_view()),
                {"admin_site": self},
                name="user_groups_change",
            )
        )
        urls.append(
            path(
                "help/",
                self.admin_view(HelpView.as_view()),
                {"admin_site": self},
                name="help",
            )
        )
        urls.append(
            path(
                "ldap_groups/",
                self.admin_view(LDAPGroupsView.as_view()),
                {"admin_site": self},
                name="ldap_groups",
            )
        )
        urls.append(
            path(
                "verification_process/<int:id>/",
                self.admin_view(VerificationApplicationProcessView.as_view()),
                {"admin_site": self},
                name="verification_process",
            )
        )
        urls.append(
            path(
                "supporter_application_process/<int:id>/",
                self.admin_view(SupporterApplicationProcessView.as_view()),
                {"admin_site": self},
                name="supporter_application_process",
            )
        )
        urls.append(
            path(
                "membership_application_process/<int:id>/",
                self.admin_view(MembershipApplicationProcessView.as_view()),
                {"admin_site": self},
                name="membership_application_process",
            )
        )
        urls.append(
            path(
                "membership_application_confirm/<int:id>/",
                self.admin_view(MembershipApplicationConfirmView.as_view()),
                {"admin_site": self},
                name="membership_application_confirm",
            )
        )
        urls.append(
            path(
                "person_actions/<int:pk>/",
                self.admin_view(PersonActionsView.as_view()),
                {"admin_site": self},
                name="person_actions",
            )
        )
        return urls
