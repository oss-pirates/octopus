from django.contrib.admin.apps import AdminConfig


class OctopusAdminConfig(AdminConfig):
    default_site = "octopus.admin.OctopusAdminSite"
