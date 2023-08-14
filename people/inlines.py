from django.contrib import admin

from .forms import PersonEventForm
from .models import Person, PersonEvent

MANUAL_EVENTS = [
    PersonEvent.Event.VERIFICATION_CANCELLED,
    PersonEvent.Event.SUPPORTER_ACCEPTED,
    PersonEvent.Event.SUPPORTER_END,
    PersonEvent.Event.SUPPORTER_BAN,
    PersonEvent.Event.SUPPORTER_BAN_END,
    PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN,
    PersonEvent.Event.SUPPORTER_SUSPENSION_END,
    PersonEvent.Event.MEMBERSHIP_END,
    PersonEvent.Event.MEMBERSHIP_EXPULSED,
    PersonEvent.Event.MEMBERSHIP_BAN,
    PersonEvent.Event.MEMBERSHIP_BAN_END,
    PersonEvent.Event.SUSPENSION_BEGIN,
    PersonEvent.Event.SUSPENSION_END,
    PersonEvent.Event.GUEST_MEMBERSHIP_END,
    PersonEvent.Event.DEATH,
]


class PersonEventInline(admin.TabularInline):
    model = PersonEvent
    form = PersonEventForm
    verbose_name_plural = "události"
    extra = 0
    ordering = ("date", "created_at")
    fields = (
        "date",
        "event",
        "note",
        "is_auto",
        "set_by",
        "created_at",
    )

    def has_add_permission(self, request, obj=None):
        if obj and obj.status == Person.Status.DEAD:
            return False
        return super().has_add_permission(request, obj)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("set_by")

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        gconfig = request.user.get_active_group_config()
        return gconfig.filter_fields(self.model, fields)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return gconfig.get_readonly_fields(self.model)

    def get_formset(self, request, obj=None, **kwargs):
        # potřebujeme si uložit `obj` např. pro `formfield_for_choice_field`
        self._parent_obj = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "event":
            kwargs["choices"] = [
                ch
                for ch in PersonEvent.Event.choices
                if ch[0] in MANUAL_EVENTS and self._parent_obj.can_event_happen(ch[0])
            ]
        return super().formfield_for_choice_field(db_field, request, **kwargs)
