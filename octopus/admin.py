from django.contrib.admin import AdminSite
from django.urls import path

from applications.views import VerificationProcessView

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
                self.admin_view(VerificationProcessView.as_view()),
                {"admin_site": self},
                name="verification_process",
            )
        )
        return urls
