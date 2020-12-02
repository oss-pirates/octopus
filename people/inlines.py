from django.contrib import admin

from .models import Person, PersonEvent

MANUAL_EVENTS_AO = [
    PersonEvent.VERIFICATION_CANCELLED,
    PersonEvent.VERIFICATION_DONE,  # TODO tohle je tu jen dočasně na hraní
    PersonEvent.SUPPORTER_ACCEPTED,
    PersonEvent.SUPPORTER_END,
    PersonEvent.SUPPORTER_BAN,
    PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
    PersonEvent.SUPPORTER_SUSPENSION_END,
    PersonEvent.MEMBERSHIP_ACCEPTED,
    PersonEvent.MEMBERSHIP_APPLICATION,
    PersonEvent.MEMBERSHIP_END,
    PersonEvent.MEMBERSHIP_EXPULSED,
    PersonEvent.MEMBERSHIP_BAN,
    PersonEvent.SUSPENSION_BEGIN,
    PersonEvent.SUSPENSION_END,
    PersonEvent.PAYMENT_DONE,
    PersonEvent.DEATH,
]


class PersonEventInline(admin.TabularInline):
    model = PersonEvent
    verbose_name_plural = "události"
    extra = 0
    can_delete = False
    fields = (
        "date",
        "event",
        "note",
        "is_auto",
        "set_by",
        "created_at",
    )
    readonly_fields = (
        "is_auto",
        "set_by",
        "created_at",
    )
    ordering = ("date", "created_at")

    def has_add_permission(self, request, obj=None):
        if obj and obj.status != Person.DEAD:
            return True
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_formset(self, request, obj=None, **kwargs):
        # potřebujeme si uložit `obj` např. pro `formfield_for_choice_field`
        self._parent_obj = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "event":
            # TODO omezit podle role uživatele (AO, PKS, ...)
            kwargs["choices"] = [
                ch
                for ch in PersonEvent.EVENT_CHOICES
                if ch[0] in MANUAL_EVENTS_AO
                and self._parent_obj.can_event_happen(ch[0])
            ]
        return super().formfield_for_choice_field(db_field, request, **kwargs)
