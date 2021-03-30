from django.apps import AppConfig
from django.contrib.admin.apps import AdminConfig


class OctopusConfig(AppConfig):
    name = "octopus"
    verbose_name = "chobotnice"


class OctopusAdminConfig(AdminConfig):
    default_site = "octopus.admin.OctopusAdminSite"
