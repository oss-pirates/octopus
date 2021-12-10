from django.contrib import admin
from django.contrib.auth.models import Group as AuthGroup
from rangefilter.filters import DateRangeFilter

from octopus.models import News
from octopus.utils import RadioBooleanListFilter

admin.site.unregister(AuthGroup)


# protože v octopus.admin je definována AdminSite, nejde tam registrovat modely,
# tak je to jako přílepek hozené sem
@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True
    list_display = ("date", "text_html", "show_on_dashboard")
    list_filter = (
        ("date", DateRangeFilter),
        ("show_on_dashboard", RadioBooleanListFilter),
    )

    def get_fields(self, request, obj=None):
        if self.has_change_permission(request) or self.has_add_permission(request):
            return ("date", "text", "show_on_dashboard")
        return ("date", "text_html", "show_on_dashboard")
