from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import EmailTemplate


@admin.register(EmailTemplate)
class EmailTemplateAdmin(SimpleHistoryAdmin):
    actions = None
    list_display = ("type", "format")
