from django.contrib.admin import AdminSite
from django.urls import path

from .views import UserGroupsChangeView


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
        return urls
